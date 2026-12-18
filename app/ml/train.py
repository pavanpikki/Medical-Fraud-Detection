import os
import json
import joblib
import numpy as np
import pandas as pd
from datetime import datetime, timezone
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, average_precision_score, confusion_matrix
from imblearn.over_sampling import SMOTE
from app.ml.feature_engineering import normalize_columns, engineer


def generate_synthetic(path="data/sample/sample_claims.csv", rows=5000):
    rng = np.random.default_rng(42)
    names = ["Ravi Kumar", "Anita Sharma", "Suresh Reddy", "Priya Devi"]
    providers = [f"PROV-{i:04d}" for i in range(1, 31)]
    diagnoses = ["I10", "E11", "J18", "M54", "N39"]
    procedures = ["99213", "99214", "J1885", "G0008", "71046"]
    fraud = rng.random(rows) < 0.08
    amounts = rng.lognormal(mean=7.2, sigma=0.65, size=rows)
    amounts[fraud] *= rng.uniform(2.5, 6.0, fraud.sum())
    frame = pd.DataFrame({
        "Patient Name": rng.choice(names, rows),
        "Patient ID": [f"PAT{rng.integers(100000,999999)}" for _ in range(rows)],
        "Provider ID": rng.choice(providers, rows),
        "ClaimAmount": np.round(amounts, 2),
        "DiagnosisCode": rng.choice(diagnoses, rows),
        "ProcedureCode": rng.choice(procedures, rows),
        "Age": rng.integers(18, 95, rows),
        "Gender": rng.choice(["Male", "Female"], rows),
        "DaysAdmitted": rng.integers(0, 8, rows),
        "Deductible": rng.integers(0, 500, rows),
        "Fraud": fraud.astype(int),
    })
    os.makedirs(os.path.dirname(path), exist_ok=True)
    frame.to_csv(path, index=False)
    return frame


def main():
    os.makedirs("models", exist_ok=True)
    os.makedirs("data/sample", exist_ok=True)
    os.makedirs("data/anonymized", exist_ok=True)
    os.makedirs("data/processed", exist_ok=True)
    source = "data/sample/sample_claims.csv"
    frame = generate_synthetic(source)
    y = frame["Fraud"].astype(int)
    X = normalize_columns(frame.drop(columns=["Fraud"]))
    X = engineer(X)
    X = X.drop(columns=["PatientID"], errors="ignore")

    numeric = X.select_dtypes(include=[np.number]).columns.tolist()
    categorical = [c for c in X.columns if c not in numeric]
    preprocessor = ColumnTransformer([
        ("num", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), numeric),
        ("cat", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("encode", OneHotEncoder(handle_unknown="ignore"))]), categorical),
    ])
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, stratify=y, random_state=42)
    X_train_pre = preprocessor.fit_transform(X_train)
    X_test_pre = preprocessor.transform(X_test)

    smote = SMOTE(random_state=42)
    X_train_bal, y_train_bal = smote.fit_resample(X_train_pre, y_train)

    models = {
        "Logistic Regression": LogisticRegression(class_weight="balanced", max_iter=1000),
        "Decision Tree": DecisionTreeClassifier(class_weight="balanced", random_state=42, max_depth=8),
        "Random Forest": RandomForestClassifier(n_estimators=150, class_weight="balanced", random_state=42, n_jobs=-1),
    }
    try:
        from xgboost import XGBClassifier
        models["XGBoost"] = XGBClassifier(n_estimators=150, max_depth=5, learning_rate=0.08, eval_metric="logloss", random_state=42)
    except Exception:
        pass
    try:
        from lightgbm import LGBMClassifier
        models["LightGBM"] = LGBMClassifier(n_estimators=150, class_weight="balanced", random_state=42, verbosity=-1)
    except Exception:
        pass

    results = {}
    best_name = None
    best_model = None
    best_score = -1
    for name, model in models.items():
        model.fit(X_train_bal, y_train_bal)
        if hasattr(model, "predict_proba"):
            prob = model.predict_proba(X_test_pre)[:, 1]
        else:
            prob = model.predict(X_test_pre)
        pred = (prob >= 0.5).astype(int)
        metrics = {
            "accuracy": float(accuracy_score(y_test, pred)),
            "precision": float(precision_score(y_test, pred, zero_division=0)),
            "recall": float(recall_score(y_test, pred, zero_division=0)),
            "f1": float(f1_score(y_test, pred, zero_division=0)),
            "roc_auc": float(roc_auc_score(y_test, prob)),
            "pr_auc": float(average_precision_score(y_test, prob)),
            "confusion_matrix": confusion_matrix(y_test, pred).tolist(),
        }
        results[name] = metrics
        if metrics["pr_auc"] > best_score:
            best_score = metrics["pr_auc"]
            best_name = name
            best_model = model

    anomaly = IsolationForest(n_estimators=150, contamination=0.08, random_state=42)
    anomaly.fit(X_train_pre)

    try:
        import tensorflow as tf
        tf.keras.utils.set_random_seed(42)
        inputs = X_train_bal.shape[1]
        ann = tf.keras.Sequential([
            tf.keras.layers.Input(shape=(inputs,)),
            tf.keras.layers.Dense(128, activation="relu"),
            tf.keras.layers.BatchNormalization(),
            tf.keras.layers.Dropout(0.25),
            tf.keras.layers.Dense(64, activation="relu"),
            tf.keras.layers.Dropout(0.20),
            tf.keras.layers.Dense(1, activation="sigmoid"),
        ])
        ann.compile(optimizer=tf.keras.optimizers.Adam(learning_rate=0.001), loss="binary_crossentropy", metrics=["AUC"])
        ann.fit(
            X_train_bal, y_train_bal,
            validation_split=0.15,
            epochs=20,
            batch_size=64,
            callbacks=[tf.keras.callbacks.EarlyStopping(patience=3, restore_best_weights=True)],
            verbose=0,
        )
        ann_probability = ann.predict(X_test_pre, verbose=0).ravel()
        ann_pred = (ann_probability >= 0.5).astype(int)
        results["ANN_MLP"] = {
            "accuracy": float(accuracy_score(y_test, ann_pred)),
            "precision": float(precision_score(y_test, ann_pred, zero_division=0)),
            "recall": float(recall_score(y_test, ann_pred, zero_division=0)),
            "f1": float(f1_score(y_test, ann_pred, zero_division=0)),
            "roc_auc": float(roc_auc_score(y_test, ann_probability)),
            "pr_auc": float(average_precision_score(y_test, ann_probability)),
            "confusion_matrix": confusion_matrix(y_test, ann_pred).tolist(),
        }
        ann.save("models/ann.keras")
    except Exception as exc:
        results["ANN_MLP"] = {"status": "unavailable", "reason": str(exc)}

    joblib.dump(best_model, "models/model.pkl")
    joblib.dump(preprocessor, "models/preprocessor.pkl")
    joblib.dump(anomaly, "models/anomaly.pkl")
    json.dump(X.columns.tolist(), open("models/feature_list.json", "w", encoding="utf-8"))
    json.dump({
        "selected_model": best_name,
        "training_date": datetime.now(timezone.utc).isoformat(),
        "dataset": source,
        "dataset_version": "synthetic-v1",
        "metrics": results,
    }, open("models/metrics.json", "w", encoding="utf-8"), indent=2)
    json.dump({"model": best_name, "features": X.columns.tolist(), "training_date": datetime.now(timezone.utc).isoformat()}, open("models/model_metadata.json", "w", encoding="utf-8"), indent=2)
    print(json.dumps(results, indent=2))
    print(f"Selected model: {best_name}")


if __name__ == "__main__":
    main()
