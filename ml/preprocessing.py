"""
FraudShield — Preprocessing & Feature Engineering
Nettoyage, encodage, normalisation et préparation des features pour l'entraînement.
"""

import pandas as pd
import numpy as np
import joblib
import os
from sklearn.preprocessing import StandardScaler, LabelEncoder

RAW_PATH      = "../data/raw/transactions.csv"
PROCESSED_DIR = "../data/processed"
MODELS_DIR    = "models"

FEATURE_COLS = [
    "amount",
    "hour",
    "day_of_week",
    "is_night",
    "is_weekend",
    "tx_count_last_hour",
    "tx_count_last_day",
    "distance_from_last_tx_km",
    "balance_before",
    "amount_to_balance_ratio",
    "is_new_beneficiary",
    "failed_attempts_before",
    "device_change",
    # Encodées
    "channel_enc",
    "country_enc",
    "currency_enc",
]

TARGET_COL = "is_fraud"


def load_raw(path: str = RAW_PATH) -> pd.DataFrame:
    df = pd.read_csv(path)
    print(f"Dataset chargé : {len(df)} lignes, {df.shape[1]} colonnes")
    return df


def check_missing(df: pd.DataFrame) -> pd.DataFrame:
    missing = df.isnull().sum()
    if missing.any():
        print(f"Valeurs manquantes détectées :\n{missing[missing > 0]}")
        df = df.fillna(df.median(numeric_only=True))
        for col in df.select_dtypes(include="object").columns:
            df[col] = df[col].fillna(df[col].mode()[0])
    else:
        print("Aucune valeur manquante.")
    return df


def encode_categoricals(df: pd.DataFrame, fit: bool = True) -> pd.DataFrame:
    """
    Encode les colonnes catégorielles avec LabelEncoder.
    fit=True  : on entraîne les encodeurs (phase training)
    fit=False : on applique les encodeurs existants (phase inférence)
    """
    encoders = {}
    for col in ["channel", "country", "currency"]:
        le = LabelEncoder()
        if fit:
            df[f"{col}_enc"] = le.fit_transform(df[col].astype(str))
            encoders[col] = le
        else:
            le = joblib.load(os.path.join(MODELS_DIR, f"le_{col}.pkl"))
            # Gérer les valeurs inconnues
            known = set(le.classes_)
            df[col] = df[col].apply(lambda x: x if x in known else le.classes_[0])
            df[f"{col}_enc"] = le.transform(df[col].astype(str))

    if fit and encoders:
        os.makedirs(MODELS_DIR, exist_ok=True)
        for col, le in encoders.items():
            joblib.dump(le, os.path.join(MODELS_DIR, f"le_{col}.pkl"))
        print(f"Encodeurs sauvegardés dans {MODELS_DIR}/")

    return df


def scale_features(df: pd.DataFrame, fit: bool = True) -> tuple[pd.DataFrame, StandardScaler]:
    scaler = StandardScaler()
    numeric_cols = ["amount", "tx_count_last_hour", "tx_count_last_day",
                    "distance_from_last_tx_km", "balance_before", "amount_to_balance_ratio",
                    "failed_attempts_before"]

    if fit:
        df[numeric_cols] = scaler.fit_transform(df[numeric_cols])
        os.makedirs(MODELS_DIR, exist_ok=True)
        joblib.dump(scaler, os.path.join(MODELS_DIR, "scaler.pkl"))
        print(f"Scaler sauvegardé dans {MODELS_DIR}/scaler.pkl")
    else:
        scaler = joblib.load(os.path.join(MODELS_DIR, "scaler.pkl"))
        df[numeric_cols] = scaler.transform(df[numeric_cols])

    return df, scaler


def preprocess(path: str = RAW_PATH, fit: bool = True) -> dict[str, pd.DataFrame]:
    """
    Retourne un dict avec les DataFrames preprocessés par institution_type
    + un DataFrame global.
    """
    df = load_raw(path)
    df = check_missing(df)
    df = encode_categoricals(df, fit=fit)
    df, _ = scale_features(df, fit=fit)

    os.makedirs(PROCESSED_DIR, exist_ok=True)

    result = {}

    # Dataset global
    global_df = df[FEATURE_COLS + [TARGET_COL, "institution_type"]].copy()
    global_path = os.path.join(PROCESSED_DIR, "all_transactions.csv")
    global_df.to_csv(global_path, index=False)
    result["all"] = global_df
    print(f"Global : {len(global_df)} transactions → {global_path}")

    # Un fichier par type d'établissement
    for inst in df["institution_type"].unique():
        sub = df[df["institution_type"] == inst][FEATURE_COLS + [TARGET_COL]].copy()
        path_out = os.path.join(PROCESSED_DIR, f"{inst}.csv")
        sub.to_csv(path_out, index=False)
        result[inst] = sub
        fraud_count = sub[TARGET_COL].sum()
        print(f"{inst:15s}: {len(sub):6d} tx | {fraud_count:4d} fraudes ({fraud_count/len(sub)*100:.2f}%)")

    return result


if __name__ == "__main__":
    print("=== FraudShield — Preprocessing ===\n")
    datasets = preprocess()
    print("\nPreprocessing terminé.")
