import json
from flask import request
from flask_login import current_user
from app import db
from app.models.database_models import AuditLog


def log_action(action, status="SUCCESS", resource=None, metadata=None):
    user_id = getattr(current_user, "id", None) if current_user and current_user.is_authenticated else None
    row = AuditLog(
        user_id=user_id,
        action=action,
        resource=resource,
        status=status,
        ip_address=request.remote_addr if request else None,
        metadata_json=json.dumps(metadata or {}, default=str),
    )
    db.session.add(row)
    db.session.commit()
