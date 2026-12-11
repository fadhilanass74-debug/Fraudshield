"""
FraudShield — Model Server (Flask)
Expose les modèles ML via HTTP pour être appelés par le backend Spring Boot.
Port : 5001
"""

from flask import Flask, request, jsonify
import numpy as np
import pandas as pd
import joblib
import os

app = Flask(__name__)

MODELS_DIR = "models"

FEATURE_COLS = [
    "amount", "hour", "day_of_week", "is_night", "is_weekend",
    "tx_count_last_hour", "tx_count_last_day", "distance_from_last_tx_km",
    "balance_before", "amount_to_balance_ratio", "is_new_beneficiary",
    "failed_attempts_before", "device_change",
    "channel_enc", "country_enc", "currency_enc",
]

INSTITUTION_MODEL_MAP = {
    "banque":       "random_forest",
    "assurance":    "isolation_forest",
    "microfinance": "xgboost",
    "dab":          "xgboost",
    "mobile_money": "random_forest",
}

# Chargement des modèles et encodeurs au démarrage
models   = {}
encoders = {}
scaler   = None


def load_artifacts():
    global scaler
    print("Chargement des artefacts ML...")

    scaler_path = os.path.join(MODELS_DIR, "scaler.pkl")
    if os.path.exists(scaler_path):
        scaler = joblib.load(scaler_path)

    for col in ["channel", "country", "currency"]:
        path = os.path.join(MODELS_DIR, f"le_{col}.pkl")
        if os.path.exists(path):
            encoders[col] = joblib.load(path)

    for inst_type in INSTITUTION_MODEL_MAP:
        path = os.path.join(MODELS_DIR, f"model_{inst_type}.pkl")
        if os.path.exists(path):
            models[inst_type] = joblib.load(path)
            print(f"  Modèle chargé : {inst_type}")
        else:
            print(f"  ATTENTION : modèle manquant pour {inst_type}")

    print(f"Artefacts chargés : {len(models)} modèles, {len(encoders)} encodeurs.")


def preprocess_input(data: dict) -> pd.DataFrame:
    """Transforme un dict JSON en DataFrame prêt pour la prédiction."""
    df = pd.DataFrame([data])

    # Encodage des colonnes catégorielles
    for col in ["channel", "country", "currency"]:
        if col in encoders:
            le = encoders[col]
            known = set(le.classes_)
            val = str(data.get(col, ""))
            df[f"{col}_enc"] = le.transform([val if val in known else le.classes_[0]])
        else:
            df[f"{col}_enc"] = 0

    # Colonnes numériques avec valeurs par défaut
    numeric_defaults = {
        "hour": 12, "day_of_week": 1, "is_night": 0, "is_weekend": 0,
        "tx_count_last_hour": 1, "tx_count_last_day": 3,
        "distance_from_last_tx_km": 5.0, "balance_before": 1000.0,
        "amount_to_balance_ratio": 0.1, "is_new_beneficiary": 0,
        "failed_attempts_before": 0, "device_change": 0,
    }
    for col, default in numeric_defaults.items():
        if col not in df.columns:
            df[col] = default

    # Normalisation
    numeric_cols = ["amount", "tx_count_last_hour", "tx_count_last_day",
                    "distance_from_last_tx_km", "balance_before",
                    "amount_to_balance_ratio", "failed_attempts_before"]
    if scaler is not None:
        df[numeric_cols] = scaler.transform(df[numeric_cols])

    return df[FEATURE_COLS]


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "models_loaded": list(models.keys()),
        "encoders_loaded": list(encoders.keys()),
    })


@app.route("/predict", methods=["POST"])
def predict():
    data = request.get_json(force=True)

    inst_type = data.get("institution_type", "banque")
    if inst_type not in models:
        return jsonify({"error": f"Modèle non disponible pour : {inst_type}"}), 400

    try:
        X = preprocess_input(data)
        model = models[inst_type]
        model_type = INSTITUTION_MODEL_MAP[inst_type]

        if model_type == "isolation_forest":
            raw = model.predict(X)
            is_fraud = int(raw[0] == -1)
            score = float(-model.score_samples(X)[0])
            # Normaliser le score entre 0 et 1 (approximation)
            fraud_probability = round(min(max((score + 0.5) / 1.0, 0.0), 1.0), 4)
        else:
            is_fraud = int(model.predict(X)[0])
            fraud_probability = round(float(model.predict_proba(X)[0][1]), 4)

        return jsonify({
            "transaction_id": data.get("transaction_id", "N/A"),
            "institution_type": inst_type,
            "is_fraud": is_fraud,
            "fraud_probability": fraud_probability,
            "risk_level": (
                "CRITIQUE" if fraud_probability >= 0.8 else
                "ÉLEVÉ"    if fraud_probability >= 0.5 else
                "MOYEN"    if fraud_probability >= 0.3 else
                "FAIBLE"
            ),
            "model_used": model_type,
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/models/status", methods=["GET"])
def models_status():
    return jsonify([
        {
            "institution_type": inst,
            "model_type": INSTITUTION_MODEL_MAP[inst],
            "loaded": inst in models,
        }
        for inst in INSTITUTION_MODEL_MAP
    ])


if __name__ == "__main__":
    load_artifacts()
    print("\nFraudShield Model Server démarré sur http://localhost:5001")
    app.run(host="0.0.0.0", port=5001, debug=False)
