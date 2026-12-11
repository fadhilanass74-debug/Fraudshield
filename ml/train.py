"""
FraudShield — Entraînement des modèles ML
Un modèle spécialisé par type d'établissement + un modèle générique.
Algorithmes : Random Forest, XGBoost, Isolation Forest (non-supervisé).
"""

import pandas as pd
import numpy as np
import joblib
import os
import json
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.metrics import (classification_report, roc_auc_score,
                              f1_score, precision_score, recall_score,
                              confusion_matrix)
from imblearn.over_sampling import SMOTE
from xgboost import XGBClassifier

PROCESSED_DIR = "../data/processed"
MODELS_DIR    = "models"
REPORTS_DIR   = "../docs/model_reports"

FEATURE_COLS = [
    "amount", "hour", "day_of_week", "is_night", "is_weekend",
    "tx_count_last_hour", "tx_count_last_day", "distance_from_last_tx_km",
    "balance_before", "amount_to_balance_ratio", "is_new_beneficiary",
    "failed_attempts_before", "device_change",
    "channel_enc", "country_enc", "currency_enc",
]

# Modèle assigné à chaque type d'établissement
INSTITUTION_MODEL_MAP = {
    "banque":       "random_forest",
    "assurance":    "isolation_forest",
    "microfinance": "xgboost",
    "dab":          "xgboost",
    "mobile_money": "random_forest",
}


def load_institution_data(inst_type: str) -> tuple[pd.DataFrame, pd.Series]:
    path = os.path.join(PROCESSED_DIR, f"{inst_type}.csv")
    df = pd.read_csv(path)
    X = df[FEATURE_COLS]
    y = df["is_fraud"]
    return X, y


def apply_smote(X_train, y_train, random_state=42):
    """Rééquilibre les classes avec SMOTE."""
    fraud_count = y_train.sum()
    normal_count = len(y_train) - fraud_count
    ratio = fraud_count / normal_count
    if ratio < 0.3:
        print(f"  SMOTE appliqué (ratio fraude = {ratio:.3f})")
        sm = SMOTE(random_state=random_state, k_neighbors=min(5, fraud_count - 1))
        X_train, y_train = sm.fit_resample(X_train, y_train)
    return X_train, y_train


def build_random_forest(X_train, y_train) -> RandomForestClassifier:
    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=12,
        min_samples_leaf=5,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)
    return model


def build_xgboost(X_train, y_train) -> XGBClassifier:
    scale_pos = (y_train == 0).sum() / (y_train == 1).sum()
    model = XGBClassifier(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.05,
        scale_pos_weight=scale_pos,
        eval_metric="aucpr",
        random_state=42,
        verbosity=0,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)
    return model


def build_isolation_forest(X_train) -> IsolationForest:
    """Modèle non-supervisé — adapté aux assurances (fraudes rares, profils atypiques)."""
    model = IsolationForest(
        n_estimators=200,
        contamination=0.035,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train)
    return model


def evaluate(model, X_test, y_test, model_type: str, inst_type: str) -> dict:
    if model_type == "isolation_forest":
        # IsolationForest retourne -1 (anomalie) ou 1 (normal)
        raw = model.predict(X_test)
        y_pred = np.where(raw == -1, 1, 0)
        scores = model.score_samples(X_test)
        # Normaliser pour AUC
        scores_norm = -scores  # plus élevé = plus suspect
        auc = roc_auc_score(y_test, scores_norm)
    else:
        y_pred = model.predict(X_test)
        y_prob = model.predict_proba(X_test)[:, 1]
        auc = roc_auc_score(y_test, y_prob)

    metrics = {
        "institution_type": inst_type,
        "model_type": model_type,
        "precision": round(precision_score(y_test, y_pred, zero_division=0), 4),
        "recall":    round(recall_score(y_test, y_pred, zero_division=0), 4),
        "f1_score":  round(f1_score(y_test, y_pred, zero_division=0), 4),
        "auc_roc":   round(auc, 4),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
    }

    print(f"\n  Precision : {metrics['precision']:.4f}")
    print(f"  Recall    : {metrics['recall']:.4f}")
    print(f"  F1-score  : {metrics['f1_score']:.4f}")
    print(f"  AUC-ROC   : {metrics['auc_roc']:.4f}")
    return metrics


def train_institution(inst_type: str) -> dict:
    print(f"\n{'='*50}")
    print(f"Entraînement : {inst_type.upper()}")
    print(f"{'='*50}")

    model_type = INSTITUTION_MODEL_MAP.get(inst_type, "xgboost")
    X, y = load_institution_data(inst_type)
    print(f"  Données : {len(X)} transactions, {y.sum()} fraudes ({y.mean()*100:.2f}%)")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    if model_type != "isolation_forest":
        X_train, y_train = apply_smote(X_train, y_train)

    print(f"  Algorithme : {model_type}")

    if model_type == "random_forest":
        model = build_random_forest(X_train, y_train)
    elif model_type == "xgboost":
        model = build_xgboost(X_train, y_train)
    elif model_type == "isolation_forest":
        model = build_isolation_forest(X_train)

    metrics = evaluate(model, X_test, y_test, model_type, inst_type)

    # Sauvegarde
    os.makedirs(MODELS_DIR, exist_ok=True)
    model_path = os.path.join(MODELS_DIR, f"model_{inst_type}.pkl")
    joblib.dump(model, model_path)
    print(f"  Modèle sauvegardé : {model_path}")

    return metrics


def train_all():
    os.makedirs(REPORTS_DIR, exist_ok=True)
    all_metrics = []

    for inst_type in INSTITUTION_MODEL_MAP.keys():
        metrics = train_institution(inst_type)
        all_metrics.append(metrics)

    # Rapport JSON global
    report_path = os.path.join(REPORTS_DIR, "metrics_report.json")
    with open(report_path, "w") as f:
        json.dump(all_metrics, f, indent=2)
    print(f"\nRapport global sauvegardé : {report_path}")

    # Résumé console
    print(f"\n{'='*50}")
    print("RÉSUMÉ DES PERFORMANCES")
    print(f"{'='*50}")
    print(f"{'Institution':<15} {'Modèle':<18} {'Recall':>8} {'F1':>8} {'AUC':>8}")
    print("-" * 60)
    for m in all_metrics:
        print(f"{m['institution_type']:<15} {m['model_type']:<18} "
              f"{m['recall']:>8.4f} {m['f1_score']:>8.4f} {m['auc_roc']:>8.4f}")


if __name__ == "__main__":
    print("=== FraudShield — Entraînement ML ===\n")
    train_all()
