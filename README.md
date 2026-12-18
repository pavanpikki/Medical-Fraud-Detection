# Enhancing Medicare Integrity

A modular academic Flask application for secure Medicare/healthcare claim fraud-risk analysis.

**Disclaimer:** This is an academic and research demonstration. It is not a certified clinical, legal, or production Medicare decision system.

## Features

- Secure registration, login, logout and role-based access (USER, ANALYST, ADMIN)
- CSV, PDF, PNG, JPG and JPEG claim uploads
- Tesseract OCR with low-confidence warning
- Deterministic HMAC pseudonymization and optional Fernet encryption
- Synthetic claim data and training pipeline
- Logistic Regression, Decision Tree, Random Forest, XGBoost, LightGBM and ANN/MLP
- SMOTE, Isolation Forest anomaly detection and configurable risk levels
- SHAP-compatible feature importance and LIME-ready local-explanation support
- Dashboard, claim results, audit logs, PDF reports and Excel exports
- CSRF, secure cookies, security headers, rate limiting and upload validation

## Windows Setup

```powershell
python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
```

Generate a Fernet key:

```powershell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Set `SECRET_KEY`, `FERNET_KEY`, `DATABASE_URL` and optional `TESSERACT_CMD` in `.env`.

Install Tesseract OCR from https://github.com/UB-Mannheim/tesseract/wiki and set the executable path if needed:

```text
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

## Train Models

```powershell
python -m app.ml.train
```

This creates a clearly labeled synthetic dataset and calculates actual metrics. It does not train on the test set or fabricate results.

## Run

```powershell
python run.py
```

Open http://127.0.0.1:5000

The local demonstration administrator is `admin` / `Admin@12345`. Override it using `ADMIN_PASSWORD` before first startup.

## Tests

```powershell
pytest -q
```

## Privacy and Security

The ML path receives pseudonymized identifiers and approved analytic fields. Patient names and sensitive free-text fields are removed or represented as pseudonyms. Raw claim text is not logged. Fernet may be used for any authorized sensitive storage.

## Project Structure

```text
app/
  routes/
  services/
  models/
  ml/
  templates/
  static/
data/
models/
reports/
uploads/
tests/
```
