from flask import Blueprint, render_template
from flask_login import login_required, current_user
from sqlalchemy import func
from app import db
from app.models.database_models import Claim, Prediction

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@login_required
def index():
    if current_user.role == "ADMIN":
        claims_query = Claim.query
    else:
        claims_query = Claim.query.filter_by(owner_id=current_user.id)
    claims = claims_query.all()
    predictions = [claim.prediction for claim in claims if claim.prediction]
    high_risk = sum(1 for p in predictions if p.risk_level in ("HIGH", "CRITICAL"))
    fraud = sum(1 for p in predictions if p.prediction == "Potential Fraud")
    genuine = len(predictions) - fraud
    avg_risk = round(sum(p.risk_score for p in predictions) / len(predictions), 1) if predictions else 0
    recent = claims[-8:]
    recent.reverse()
    return render_template(
        "dashboard/index.html",
        total=len(claims),
        fraud=fraud,
        genuine=genuine,
        high_risk=high_risk,
        avg_risk=avg_risk,
        recent=recent,
        predictions=predictions,
    )
