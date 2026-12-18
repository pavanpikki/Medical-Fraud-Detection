import os
from datetime import timedelta
from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from dotenv import load_dotenv

load_dotenv()

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
limiter = Limiter(key_func=get_remote_address, default_limits=["200 per hour"])


def create_app(test_config=None):
    app = Flask(__name__)
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(os.path.join(app.root_path, "..", "instance"), exist_ok=True)
    os.makedirs(os.path.join(app.root_path, "..", "uploads"), exist_ok=True)
    os.makedirs(os.path.join(app.root_path, "..", "reports"), exist_ok=True)
    app.config.from_object("app.config.Config")
    if test_config:
        app.config.update(test_config)

    app.config["SECRET_KEY"] = app.config["SECRET_KEY"] or os.urandom(32)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = app.config.get("SESSION_COOKIE_SECURE", False)
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=8)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "warning"

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; style-src 'self' https://cdn.jsdelivr.net; img-src 'self' data:; font-src 'self' https://cdn.jsdelivr.net"
        response.headers["Permissions-Policy"] = "camera=(), geolocation=(), microphone=()"
        return response

    from app.models.database_models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from app.routes.auth_routes import auth_bp
    from app.routes.dashboard_routes import dashboard_bp
    from app.routes.claim_routes import claim_bp
    from app.routes.admin_routes import admin_bp
    from app.routes.report_routes import report_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(claim_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(report_bp)

    with app.app_context():
        db.create_all()
        seed_demo_admin(app)

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors.html", code=404, message="The requested resource was not found."), 404

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors.html", code=403, message="You are not authorized to access this resource."), 403

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        return render_template("errors.html", code=500, message="An unexpected server error occurred."), 500

    return app


def seed_demo_admin(app):
    from app.models.database_models import User
    admin = db.session.query(User).filter_by(username="admin").first()
    if not admin:
        admin = User(username="admin", email="admin@local.demo", role="ADMIN", active=True)
        admin.set_password(os.getenv("ADMIN_PASSWORD", "Admin@12345"))
        db.session.add(admin)
        db.session.commit()
