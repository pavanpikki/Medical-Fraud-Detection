import io
import os
import pytest
from app import create_app, db
from app.models.database_models import User
from app.services.anonymization import anonymize_mapping
from app.services.validation import validate_upload


@pytest.fixture()
def app(tmp_path):
    os.makedirs(tmp_path / "uploads", exist_ok=True)
    application = create_app({
        "TESTING": True,
        "WTF_CSRF_ENABLED": False,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'test.db'}",
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
    })
    with application.app_context():
        yield application
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def test_anonymization_removes_sensitive_names():
    source = {"Patient Name": "Ravi Kumar", "Patient ID": "PAT123", "ClaimAmount": 5000}
    result = anonymize_mapping(source)
    assert result["Patient Name"].startswith("PATIENT_")
    assert result["Patient ID"].startswith("ENTITY_ID_")
    assert result["ClaimAmount"] == 5000
    assert result["Patient Name"] != source["Patient Name"]


def test_login_page(client):
    response = client.get("/login")
    assert response.status_code == 200


def test_register_and_login(client):
    response = client.post("/register", data={"username": "analyst1", "email": "a@example.com", "password": "StrongPass123"}, follow_redirects=True)
    assert b"Account created" in response.data
    response = client.post("/login", data={"username": "analyst1", "password": "StrongPass123"}, follow_redirects=True)
    assert response.status_code == 200
    assert b"Fraud Risk Dashboard" in response.data


def test_invalid_registration_password(client):
    response = client.post("/register", data={"username": "user1", "email": "u@example.com", "password": "weak"})
    assert b"Password must be" in response.data


def test_unauthorized_admin(client):
    client.post("/register", data={"username": "basic", "email": "basic@example.com", "password": "StrongPass123"})
    client.post("/login", data={"username": "basic", "password": "StrongPass123"})
    assert client.get("/admin/").status_code == 403


def test_reject_executable_upload(app):
    from werkzeug.datastructures import FileStorage
    file = FileStorage(stream=io.BytesIO(b"MZ"), filename="malware.exe", content_type="application/octet-stream")
    filename, error = validate_upload(file, 20 * 1024 * 1024)
    assert filename is None
    assert "executable" in error.lower() or "unsupported" in error.lower()


def test_empty_upload(app):
    from werkzeug.datastructures import FileStorage
    file = FileStorage(stream=io.BytesIO(b""), filename="claims.csv", content_type="text/csv")
    filename, error = validate_upload(file, 20 * 1024 * 1024)
    assert filename is None
    assert "empty" in error.lower()
