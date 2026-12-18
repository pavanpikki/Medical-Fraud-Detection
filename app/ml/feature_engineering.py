import pandas as pd
import numpy as np


def aliases():
    return {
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


def normalize_columns(frame):
    def key(value):
        return "".join(ch for ch in str(value).strip().lower() if ch.isalnum())

    mapping = {key(c): c for c in frame.columns}
    result = pd.DataFrame(index=frame.index)
    for target, choices in aliases().items():
        for choice in choices:
            if key(choice) in mapping:
                result[target] = pd.to_numeric(frame[mapping[key(choice)]], errors="coerce") if target not in {"ProviderID", "PatientID", "DiagnosisCode", "ProcedureCode", "Gender"} else frame[mapping[key(choice)]]
                break
        if target not in result:
            result[target] = np.nan
    return result


def engineer(frame):
    frame = frame.copy()
    frame["ClaimAmount"] = pd.to_numeric(frame["ClaimAmount"], errors="coerce").fillna(frame["ClaimAmount"].median() if frame["ClaimAmount"].notna().any() else 0)
    frame["Age"] = pd.to_numeric(frame["Age"], errors="coerce").fillna(50)
    frame["DaysAdmitted"] = pd.to_numeric(frame["DaysAdmitted"], errors="coerce").fillna(0)
    frame["Deductible"] = pd.to_numeric(frame["Deductible"], errors="coerce").fillna(0)
    frame["ClaimAmountPerDay"] = frame["ClaimAmount"] / (frame["DaysAdmitted"] + 1)
    frame["DeductibleRatio"] = frame["Deductible"] / (frame["ClaimAmount"] + 1)
    frame["ProviderClaimCount"] = frame.groupby("ProviderID")["ClaimAmount"].transform("count") if "ProviderID" in frame else 0
    frame["ProviderAverageAmount"] = frame.groupby("ProviderID")["ClaimAmount"].transform("mean") if "ProviderID" in frame else frame["ClaimAmount"]
    frame["AmountVsProviderAverage"] = frame["ClaimAmount"] / (frame["ProviderAverageAmount"] + 1)
    return frame
