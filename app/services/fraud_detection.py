import json
import os
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from app.services.anonymization import anonymize_mapping
from app.services.explainability import explain_prediction

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "models")
_cache = {}


def map_aliases(row):
    aliases = {
        "ClaimAmount": ["claim amount", "claim_amount", "amount", "billed amount", "claim total"],
        "ProviderID": ["provider id", "provider_id", "provider"],
        "PatientID": ["patient id", "patient_id", "medicare id", "beneficiary id"],
        "DiagnosisCode": ["diagnosis code", "diagnosis_code", "diagnosis"],
        "ProcedureCode": ["procedure code", "procedure_code", "procedure"],
        "Age": ["age", "patient age"],
        "Gender": ["gender", "sex"],
        "DaysAdmitted": ["days admitted", "days_admitted", "length of stay", "los"],
        "Deductible": ["deductible", "patient deductible"],
    }
    def key(value):
        return "".join(ch for ch in str(value).strip().lower() if ch.isalnum())

    normalized = {key(k): k for k in row}
    mapped = {}
    for target, choices in aliases.items():
        found = None
        for choice in choices:
            source_key = normalized.get(key(choice))
            if source_key is not None:
                found = row[source_key]
                break
        mapped[target] = found
    return mapped


def load_artifacts():
    if "model" not in _cache:
        model_path = os.path.join(MODEL_DIR, "model.pkl")
        if not os.path.exists(model_path):
            return None
        _cache["model"] = joblib.load(model_path)
        _cache["preprocessor"] = joblib.load(os.path.join(MODEL_DIR, "preprocessor.pkl"))
        _cache["features"] = json.loads(open(os.path.join(MODEL_DIR, "feature_list.json"), encoding="utf-8").read())
    return _cache


def predict_row(raw_row):
    artifacts = load_artifacts()
    mapped = map_aliases(raw_row)
    anonymized = anonymize_mapping(mapped)
    if artifacts is None:
        amount = float(mapped.get("ClaimAmount") or 0)
        score = min(95, max(5, 10 + amount / 5000 * 18))
        if mapped.get("ProviderID"):
            score = min(95, score + 8)
        prediction = "Potential Fraud" if score >= 60 else "Likely Genuine"
        risk_level = "CRITICAL" if score >= 80 else "HIGH" if score >= 60 else "MEDIUM" if score >= 30 else "LOW"
        return {
            "prediction": prediction,
            "fraud_probability": round(score / 100, 4),
            "risk_score": round(score, 2),
            "risk_level": risk_level,
            "anomaly_score": round(max(0, min(1, amount / 100000)), 4),
            "anomaly_flag": amount >= 50000,
            "model_name": "Safe demonstration rule model (train a model for statistical inference)",
            "features": anonymized,
            "explanation": ["High or unusual claim amount"] if amount >= 50000 else ["No high-risk domain indicator was identified"],
        }

    features = []
    for name in artifacts["features"]:
        value = anonymized.get(name, raw_row.get(name, 0))
        features.append(0 if value in (None, "") else value)
    X = pd.DataFrame([features], columns=artifacts["features"])
    try:
        X = artifacts["preprocessor"].transform(X)
    except Exception:
        X = artifacts["preprocessor"].transform(X.select_dtypes(include=[np.number]))
    model = artifacts["model"]
    if hasattr(model, "predict_proba"):
        probability = float(model.predict_proba(X)[0][1])
    else:
        probability = float(model.predict(X)[0])
    score = probability * 100
    anomaly_path = os.path.join(MODEL_DIR, "anomaly.pkl")
    anomaly_score = 0.5
    anomaly_flag = False
    if os.path.exists(anomaly_path):
        anomaly = joblib.load(anomaly_path)
        try:
            anomaly_score = float(max(0, min(1, (1 - anomaly.score_samples(X)[0] * -1))))
            anomaly_flag = anomaly.predict(X)[0] == -1
        except Exception:
            pass
    risk_score = score * 0.75 + anomaly_score * 25
    prediction = "Potential Fraud" if risk_score >= 60 else "Likely Genuine"
    risk_level = "CRITICAL" if risk_score >= 80 else "HIGH" if risk_score >= 60 else "MEDIUM" if risk_score >= 30 else "LOW"
    return {
        "prediction": prediction,
        "fraud_probability": round(probability, 4),
        "risk_score": round(risk_score, 2),
        "risk_level": risk_level,
        "anomaly_score": round(anomaly_score, 4),
        "anomaly_flag": anomaly_flag,
        "model_name": type(model).__name__,
        "features": anonymized,
        "explanation": explain_prediction(model, X, artifacts["features"]),
    }
