from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from app import db
from app.models.database_models import User, Claim, AuditLog, ModelVersion
from app.services.audit_service import log_action

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def require_admin():
    if not current_user.is_authenticated or current_user.role != "ADMIN":
        abort(403)


@admin_bp.route("/")
@login_required
def index():
    require_admin()
    return render_template(
        "admin/index.html",
        users=User.query.count(),
        active_users=User.query.filter_by(active=True).count(),
        claims=Claim.query.count(),
        audit_events=AuditLog.query.count(),
        users_list=User.query.order_by(User.created_at.desc()).limit(20).all(),
        logs=AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(30).all(),
        models=ModelVersion.query.order_by(ModelVersion.created_at.desc()).all(),
    )


@admin_bp.route("/users/<int:user_id>/role", methods=["POST"])
@login_required
def change_role(user_id):
    require_admin()
    user = db.session.get(User, user_id)
    role = request.form.get("role")
    if not user or role not in ("ADMIN", "ANALYST", "USER"):
        abort(400)
    old_role = user.role
    user.role = role
    db.session.commit()
    log_action("ROLE_CHANGED", resource=f"user:{user.id}", metadata={"from": old_role, "to": role})
    flash("User role updated.", "success")
    return redirect(url_for("admin.index"))


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@login_required
def toggle_user(user_id):
    require_admin()
    user = db.session.get(User, user_id)
    if not user or user.id == current_user.id:
        abort(400)
    user.active = not user.active
    db.session.commit()
    log_action("USER_STATUS_CHANGED", resource=f"user:{user.id}", metadata={"active": user.active})
    flash("User status updated.", "success")
    return redirect(url_for("admin.index"))
