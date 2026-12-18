import hashlib
import hmac
import os
import re

SENSITIVE_FIELDS = {
    "patient_name", "patient", "name", "patient_id", "medicare_id", "beneficiary_id",
    "provider_name", "provider", "provider_id", "phone", "phone_number", "email",
    "address", "zip", "zipcode", "dob", "date_of_birth", "ssn", "social_security_number",
    "insurance_number", "medical_record_number", "mrn"
}


def _secret():
    return os.getenv("PSEUDONYMIZE_SECRET", os.getenv("SECRET_KEY", "demo-pseudonym-secret")).encode()


def pseudonymize(value, prefix):
    if value is None or str(value).strip() == "":
        return ""
    digest = hmac.new(_secret(), str(value).strip().encode(), hashlib.sha256).hexdigest()[:8].upper()
    return f"{prefix}_{digest}"


def _normalized(key):
    return re.sub(r"[^a-z0-9]", "_", str(key).strip().lower())


def anonymize_mapping(data):
    result = {}
    for key, value in data.items():
        normalized = _normalized(key)
        if normalized in SENSITIVE_FIELDS:
            if normalized in {"patient_name", "patient", "name"}:
                result[key] = pseudonymize(value, "PATIENT")
            elif "provider" in normalized:
                result[key] = pseudonymize(value, "PROVIDER")
            elif normalized in {"phone", "phone_number", "email", "address", "zip", "zipcode",
                                "dob", "date_of_birth", "ssn", "insurance_number", "mrn",
                                "medical_record_number"}:
                result[key] = ""
            else:
                result[key] = pseudonymize(value, "ENTITY_ID")
        else:
            result[key] = value
    return result
