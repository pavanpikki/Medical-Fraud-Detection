from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from app import db, limiter
from app.models.database_models import User
from app.services.audit_service import log_action
import re

auth_bp = Blueprint("auth", __name__)


def valid_password(password):
    return len(password) >= 10 and re.search(r"[A-Z]", password) and re.search(r"[a-z]", password) and re.search(r"\d", password)


@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("10 per hour")
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not re.fullmatch(r"[A-Za-z0-9_.-]{3,80}", username):
            flash("Username must contain 3-80 letters, numbers, dots, underscores or hyphens.", "danger")
        elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            flash("Enter a valid email address.", "danger")
        elif not valid_password(password):
            flash("Password must be 10+ characters with uppercase, lowercase and a number.", "danger")
        elif User.query.filter((User.username == username) | (User.email == email)).first():
            flash("Username or email already exists.", "danger")
        else:
            user = User(username=username, email=email, role="USER", active=True)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            log_action("USER_CREATED", resource=f"user:{user.id}", metadata={"username": username})
            flash("Account created. You can now log in.", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute")
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()
        if not user or not user.active or not user.check_password(password):
            log_action("LOGIN_FAILED", "FAILURE", resource=f"user:{username}", metadata={"reason": "invalid_credentials"})
            flash("Invalid username or password.", "danger")
        else:
            login_user(user)
            log_action("LOGIN_SUCCESS", resource=f"user:{user.id}")
            return redirect(url_for("dashboard.index"))
    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    log_action("LOGOUT", resource=f"user:{current_user.id}")
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
