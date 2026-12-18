import os
import json
from flask import Blueprint, send_file, abort
from flask_login import login_required, current_user
from openpyxl import Workbook
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from app import db
from app.models.database_models import Claim, Report
from app.services.audit_service import log_action

report_bp = Blueprint("reports", __name__, url_prefix="/reports")


def authorize(claim):
    if not claim or (current_user.role not in ("ADMIN", "ANALYST") and claim.owner_id != current_user.id):
        abort(403)


@report_bp.route("/claim/<int:claim_id>/pdf")
@login_required
def pdf(claim_id):
    claim = db.session.get(Claim, claim_id)
    authorize(claim)
    os.makedirs("reports", exist_ok=True)
    path = os.path.abspath(os.path.join("reports", f"{claim.reference}.pdf"))
    pdf = canvas.Canvas(path, pagesize=letter)
    pdf.setTitle("Synthetic Medicare Fraud Risk Report")
    pdf.drawString(50, 760, "Enhancing Medicare Integrity")
    pdf.drawString(50, 742, "Secure Medicare Fraud Risk Assessment - Academic Demonstration")
    prediction = claim.prediction
    lines = [
        f"Claim Reference: {claim.reference}",
        f"Prediction: {prediction.prediction if prediction else 'Not analyzed'}",
        f"Fraud Probability: {round(prediction.fraud_probability * 100, 2) if prediction else 0}%",
        f"Risk Score: {prediction.risk_score if prediction else 0}/100",
        f"Risk Level: {prediction.risk_level if prediction else 'LOW'}",
        f"Anomaly Score: {prediction.anomaly_score if prediction else 0}",
        f"Model: {prediction.model_name if prediction else 'N/A'}",
        "Sensitive data: masked and/or pseudonymized.",
        "Disclaimer: This is not a certified clinical, legal or Medicare decision system.",
    ]
    y = 700
    for line in lines:
        pdf.drawString(50, y, line)
        y -= 24
    pdf.save()
    db.session.add(Report(user_id=current_user.id, claim_id=claim.id, report_type="PDF", file_path=path))
    db.session.commit()
    log_action("REPORT_GENERATED", resource=claim.reference, metadata={"type": "PDF"})
    return send_file(path, as_attachment=True, download_name=f"{claim.reference}.pdf")


@report_bp.route("/claim/<int:claim_id>/excel")
@login_required
def excel(claim_id):
    claim = db.session.get(Claim, claim_id)
    authorize(claim)
    os.makedirs("reports", exist_ok=True)
    path = os.path.abspath(os.path.join("reports", f"{claim.reference}.xlsx"))
    wb = Workbook()
    ws = wb.active
    ws.title = "Anonymized Claim Report"
    ws.append(["Reference", "Prediction", "Fraud Probability", "Risk Score", "Risk Level", "Anomaly Score", "Model"])
    prediction = claim.prediction
    ws.append([
        claim.reference,
        prediction.prediction if prediction else "",
        prediction.fraud_probability if prediction else "",
        prediction.risk_score if prediction else "",
        prediction.risk_level if prediction else "",
        prediction.anomaly_score if prediction else "",
        prediction.model_name if prediction else "",
    ])
    wb.save(path)
    db.session.add(Report(user_id=current_user.id, claim_id=claim.id, report_type="EXCEL", file_path=path))
    db.session.commit()
    log_action("EXPORT_CREATED", resource=claim.reference, metadata={"type": "EXCEL"})
    return send_file(path, as_attachment=True, download_name=f"{claim.reference}.xlsx")
