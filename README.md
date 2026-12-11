# FraudShield — Système de détection de fraude multi-établissements

Projet PFE — L3 Génie Logiciel  
Stack : Python (ML) + Java Spring Boot (API REST) + PostgreSQL

---

## Architecture

```
fraudshield/
├── data/
│   ├── raw/                    # Dataset brut généré
│   ├── processed/              # Dataset préprocessé par établissement
│   └── generate_dataset.py     # Générateur de données synthétiques
├── ml/
│   ├── preprocessing.py        # Nettoyage, encodage, normalisation
│   ├── train.py                # Entraînement des modèles ML
│   ├── serve_model.py          # Serveur Flask (port 5001)
│   └── models/                 # Modèles .pkl sérialisés
├── backend/                    # Spring Boot (port 8080)
│   ├── pom.xml
│   └── src/main/java/com/fraudshield/
│       ├── controller/         # Endpoints REST
│       ├── service/            # Logique métier + appel Flask
│       ├── model/              # Entités JPA + DTOs
│       ├── repository/         # Requêtes JPA
│       └── config/             # Swagger, CORS, RestTemplate
├── dashboard/                  # Interface HTML/JS
├── docs/                       # Rapport, collection Postman
└── requirements.txt
```

---

## Lancement du projet

### 1. Prérequis
- Python 3.10+
- Java 17
- Maven
- PostgreSQL (base `fraudshield_db` créée)

### 2. Créer la base de données PostgreSQL
```sql
CREATE DATABASE fraudshield_db;
```

### 3. Pipeline Python — dans le dossier `ml/`

```bash
# Installation des dépendances
cd fraudshield/
pip install -r requirements.txt

# Génération du dataset
cd data/
python generate_dataset.py

# Preprocessing
cd ../ml/
python preprocessing.py

# Entraînement des modèles (prend 2-5 min)
python train.py

# Démarrage du model server
python serve_model.py
# → http://localhost:5001
```

### 4. Backend Spring Boot — dans le dossier `backend/`

```bash
cd backend/
mvn spring-boot:run
# → http://localhost:8080
```

### 5. Swagger UI
Ouvrir : http://localhost:8080/swagger-ui.html

---

## Endpoints REST

| Méthode | URL                        | Description                          |
|---------|----------------------------|--------------------------------------|
| POST    | `/api/v1/predict`          | Analyser une transaction             |
| GET     | `/api/v1/transactions`     | Lister toutes les transactions       |
| GET     | `/api/v1/transactions?institutionType=banque` | Filtrer par établissement |
| GET     | `/api/v1/reports`          | Rapport statistique global           |
| GET     | `/api/v1/models/status`    | Statut des modèles ML                |

---

## Exemple de requête POST /predict

```json
{
  "institutionType": "banque",
  "amount": 15000.00,
  "currency": "XOF",
  "channel": "virement",
  "country": "SN",
  "hour": 2,
  "dayOfWeek": 6,
  "isNight": true,
  "isWeekend": true,
  "txCountLastHour": 12,
  "txCountLastDay": 35,
  "distanceFromLastTxKm": 850.0,
  "balanceBefore": 2000.0,
  "isNewBeneficiary": true,
  "failedAttemptsBefore": 3,
  "deviceChange": true
}
```

Réponse attendue :
```json
{
  "transactionId": "TXN-...",
  "institutionType": "banque",
  "isFraud": true,
  "fraudProbability": 0.9231,
  "riskLevel": "CRITIQUE",
  "modelUsed": "random_forest",
  "message": "Prédiction effectuée avec succès"
}
```

---

## Types d'établissements & modèles

| Établissement | Modèle ML         | Taux de fraude simulé |
|---------------|-------------------|-----------------------|
| banque        | Random Forest     | ~1.2%                 |
| assurance     | Isolation Forest  | ~3.5%                 |
| microfinance  | XGBoost           | ~2.5%                 |
| dab           | XGBoost           | ~0.8%                 |
| mobile_money  | Random Forest     | ~1.8%                 |
