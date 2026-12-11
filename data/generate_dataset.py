"""
FraudShield — Générateur de dataset synthétique
Produit des transactions réalistes pour 5 types d'établissements financiers.
"""

import pandas as pd
import numpy as np
import random
import os
from datetime import datetime, timedelta

SEED = 42
np.random.seed(SEED)
random.seed(SEED)

INSTITUTION_TYPES = ["banque", "assurance", "microfinance", "dab", "mobile_money"]

# Profils de fraude par type d'établissement
FRAUD_PROFILES = {
    "banque": {
        "fraud_rate": 0.012,
        "avg_amount": 1500,
        "std_amount": 3000,
        "fraud_amount_multiplier": 4.5,
        "currencies": ["XOF", "EUR", "USD"],
        "channels": ["virement", "carte", "prelevement", "cheque"],
    },
    "assurance": {
        "fraud_rate": 0.035,
        "avg_amount": 800,
        "std_amount": 1200,
        "fraud_amount_multiplier": 6.0,
        "currencies": ["XOF", "EUR"],
        "channels": ["sinistre_auto", "sinistre_habitation", "sinistre_sante", "rachat"],
    },
    "microfinance": {
        "fraud_rate": 0.025,
        "avg_amount": 150,
        "std_amount": 200,
        "fraud_amount_multiplier": 3.0,
        "currencies": ["XOF"],
        "channels": ["pret", "epargne", "remboursement"],
    },
    "dab": {
        "fraud_rate": 0.008,
        "avg_amount": 100,
        "std_amount": 80,
        "fraud_amount_multiplier": 5.0,
        "currencies": ["XOF", "EUR"],
        "channels": ["retrait", "depot", "consultation"],
    },
    "mobile_money": {
        "fraud_rate": 0.018,
        "avg_amount": 60,
        "std_amount": 90,
        "fraud_amount_multiplier": 3.5,
        "currencies": ["XOF"],
        "channels": ["transfert_p2p", "paiement_marchand", "recharge", "retrait_agence"],
    },
}

COUNTRY_CITIES = {
    "SN": ["Dakar", "Thiès", "Ziguinchor", "Saint-Louis", "Kaolack"],
    "CI": ["Abidjan", "Bouaké", "Daloa", "Yamoussoukro", "San-Pédro"],
    "ML": ["Bamako", "Ségou", "Mopti", "Sikasso", "Gao"],
    "BF": ["Ouagadougou", "Bobo-Dioulasso", "Koudougou", "Ouahigouya"],
    "BJ": ["Cotonou", "Porto-Novo", "Parakou", "Natitingou"],
}


def random_date(start_days_ago=365):
    start = datetime.now() - timedelta(days=start_days_ago)
    delta = timedelta(seconds=random.randint(0, start_days_ago * 86400))
    return start + delta


def generate_transaction(inst_type: str, is_fraud: bool) -> dict:
    profile = FRAUD_PROFILES[inst_type]
    amount_base = abs(np.random.normal(profile["avg_amount"], profile["std_amount"]))
    amount = amount_base * profile["fraud_amount_multiplier"] if is_fraud else amount_base
    amount = round(max(amount, 1.0), 2)

    country = random.choice(list(COUNTRY_CITIES.keys()))
    city = random.choice(COUNTRY_CITIES[country])
    tx_date = random_date()

    # Features temporelles
    hour = tx_date.hour
    is_night = 1 if (hour < 6 or hour >= 22) else 0
    is_weekend = 1 if tx_date.weekday() >= 5 else 0

    # Simulation de fréquence anormale pour les fraudes
    tx_count_last_hour = random.randint(5, 30) if is_fraud else random.randint(0, 5)
    tx_count_last_day = random.randint(15, 60) if is_fraud else random.randint(1, 12)

    # Distance géographique anormale
    distance_km = round(random.uniform(200, 2000), 1) if is_fraud else round(random.uniform(0, 50), 1)

    # Solde avant transaction
    balance_before = round(random.uniform(500, 50000), 2)
    # Pour une fraude, le montant dépasse souvent le solde habituel
    amount_to_balance_ratio = round(amount / (balance_before + 1), 4)

    return {
        "transaction_id": f"TXN-{inst_type[:3].upper()}-{random.randint(100000, 999999)}",
        "institution_type": inst_type,
        "amount": amount,
        "currency": random.choice(profile["currencies"]),
        "channel": random.choice(profile["channels"]),
        "country": country,
        "city": city,
        "hour": hour,
        "day_of_week": tx_date.weekday(),
        "is_night": is_night,
        "is_weekend": is_weekend,
        "tx_count_last_hour": tx_count_last_hour,
        "tx_count_last_day": tx_count_last_day,
        "distance_from_last_tx_km": distance_km,
        "balance_before": balance_before,
        "amount_to_balance_ratio": amount_to_balance_ratio,
        "is_new_beneficiary": 1 if (is_fraud and random.random() < 0.75) else random.randint(0, 1),
        "failed_attempts_before": random.randint(2, 8) if is_fraud else random.randint(0, 1),
        "device_change": 1 if (is_fraud and random.random() < 0.6) else 0,
        "timestamp": tx_date.isoformat(),
        "is_fraud": int(is_fraud),
    }


def generate_dataset(n_total: int = 50000) -> pd.DataFrame:
    records = []
    per_institution = n_total // len(INSTITUTION_TYPES)

    for inst_type in INSTITUTION_TYPES:
        fraud_rate = FRAUD_PROFILES[inst_type]["fraud_rate"]
        n_fraud = int(per_institution * fraud_rate)
        n_normal = per_institution - n_fraud

        for _ in range(n_fraud):
            records.append(generate_transaction(inst_type, is_fraud=True))
        for _ in range(n_normal):
            records.append(generate_transaction(inst_type, is_fraud=False))

    df = pd.DataFrame(records)
    df = df.sample(frac=1, random_state=SEED).reset_index(drop=True)
    return df


if __name__ == "__main__":
    print("Génération du dataset FraudShield...")
    df = generate_dataset(n_total=50000)

    os.makedirs("raw", exist_ok=True)
    output_path = "raw/transactions.csv"
    df.to_csv(output_path, index=False)

    print(f"\nDataset généré : {len(df)} transactions")
    print(f"Dont fraudes   : {df['is_fraud'].sum()} ({df['is_fraud'].mean()*100:.2f}%)")
    print(f"\nDistribution par établissement :")
    print(df.groupby("institution_type")["is_fraud"].agg(["count", "sum", "mean"])
          .rename(columns={"count": "total", "sum": "fraudes", "mean": "taux"})
          .assign(taux=lambda x: (x["taux"] * 100).round(2).astype(str) + "%"))
    print(f"\nFichier sauvegardé : {output_path}")
