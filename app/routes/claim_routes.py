import os
import uuid
import json
import hashlib
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
import pandas as pd

from app import db
from app.models.database_models import Claim, Prediction, UploadedFile
from app.services.validation import validate_upload, valid_claim_amount
from app.services.anonymization import anonymize_mapping
from app.services.ocr_service import extract_text, extract_fields
from app.services.fraud_detection import predict_row
from app.services.audit_service import log_action

claim_bp = Blueprint("claims", __name__, url_prefix="/claims")


@claim_bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    result = None
    if request.method == "POST":
        file = request.files.get("claim_file")
        if not file:
            flash("Choose a CSV, PDF, PNG, JPG or JPEG file.", "danger")
            return redirect(url_for("claims.upload"))
        filename, error = validate_upload(file, 20 * 1024 * 1024)
        if error:
            log_action("FILE_UPLOAD", "FAILURE", metadata={"reason": error})
            flash(error, "danger")
            return redirect(url_for("claims.upload"))

        os.makedirs("uploads", exist_ok=True)
        stored_name = f"{uuid.uuid4().hex}_{filename}"
        path = os.path.join("uploads", stored_name)
        file.save(path)
        sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
        ext = os.path.splitext(filename)[1].lower()
        log_action("FILE_UPLOAD", resource=stored_name, metadata={"extension": ext, "size": os.path.getsize(path)})

        raw_rows = []
        warning = None
        try:
            if ext == ".csv":
                frame = pd.read_csv(path)
                if frame.empty:
                    raise ValueError("CSV contains no rows")
                raw_rows = frame.head(50).fillna("").to_dict("records")
            elif ext == ".pdf" or ext in {".png", ".jpg", ".jpeg"}:
                text, warning = extract_text(path, ext)
                raw_rows = [extract_fields(text)]
                log_action("OCR_COMPLETED", resource=stored_name, metadata={"warning": bool(warning)})
            else:
                raise ValueError("Unsupported file")
        except Exception as exc:
            flash(f"Could not process file: {exc}", "danger")
            return redirect(url_for("claims.upload"))

        predictions = []
        for raw_row in raw_rows:
            if "Claim Amount" in raw_row:
                raw_row["ClaimAmount"] = raw_row.pop("Claim Amount")
            anonymized = anonymize_mapping(raw_row)
            amount = valid_claim_amount(raw_row.get("ClaimAmount") or raw_row.get("claim_amount") or raw_row.get("Claim Amount") or 0)
            prediction = predict_row(raw_row)

            reference = f"CLM-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
            claim = Claim(
                reference=reference,
                owner_id=current_user.id,
                patient_token=anonymized.get("Patient ID") or anonymized.get("PatientID"),
                provider_token=anonymized.get("Provider ID") or anonymized.get("ProviderID"),
                claim_amount=amount,
                diagnosis_code=str(raw_row.get("Diagnosis Code") or raw_row.get("DiagnosisCode") or "")[:30] or None,
                procedure_code=str(raw_row.get("Procedure Code") or raw_row.get("ProcedureCode") or "")[:30] or None,
                source_type=ext.lstrip(".").upper(),
                anonymized_json=json.dumps(anonymized, default=str),
            )
            db.session.add(claim)
            db.session.flush()
            pred = Prediction(
                claim_id=claim.id,
                prediction=prediction["prediction"],
                fraud_probability=prediction["fraud_probability"],
                risk_score=prediction["risk_score"],
                risk_level=prediction["risk_level"],
                anomaly_score=prediction["anomaly_score"],
                anomaly_flag=prediction["anomaly_flag"],
                model_name=prediction["model_name"],
                explanation_json=json.dumps(prediction["explanation"], default=str),
            )
            db.session.add(pred)
            upload_row = UploadedFile(
                user_id=current_user.id,
                claim_id=claim.id,
                original_name=filename,
                stored_name=stored_name,
                file_type=ext.lstrip(".").upper(),
                size_bytes=os.path.getsize(path),
                sha256=sha,
            )
            db.session.add(upload_row)
            predictions.append(claim)

        db.session.commit()
        log_action("ANONYMIZATION_COMPLETED", resource=stored_name)
        log_action("CLAIM_ANALYZED", resource=stored_name, metadata={"count": len(predictions)})
        flash(f"{len(predictions)} claim(s) processed securely.", "success")
        if warning:
            flash(warning, "warning")
        if len(predictions) == 1:
            return redirect(url_for("claims.result", claim_id=predictions[0].id))
        result = predictions
    return render_template("claims/upload.html", result=result)


@claim_bp.route("/<int:claim_id>")
@login_required
def result(claim_id):
    claim = db.session.get(Claim, claim_id)
    if not claim or (current_user.role not in ("ADMIN", "ANALYST") and claim.owner_id != current_user.id):
        abort(403)
    explanation_items = []
    if claim.prediction and claim.prediction.explanation_json:
        try:
            explanation_items = json.loads(claim.prediction.explanation_json)
        except Exception:
            explanation_items = []
    return render_template("claims/result.html", claim=claim, explanation_items=explanation_items)
