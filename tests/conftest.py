# ---- Test settings: must be set BEFORE the app is imported ----
import os
import tempfile
from pathlib import Path

_tmp = tempfile.mkdtemp()
# Tests use a throw-away SQLite file, so your real PostgreSQL data is never touched
os.environ["DATABASE_URL"] = "sqlite:///" + Path(_tmp, "test.db").as_posix()
os.environ["SECRET_KEY"] = "test-secret-key-used-only-by-pytest-0123456789"
os.environ["SMTP_HOST"] = ""   # never send real emails during tests

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.main import api
from app.models import User

PASSWORD = "Test@1234"


@pytest.fixture(autouse=True)
def clean_db(tmp_path, monkeypatch):
    """Runs before EVERY test: empty tables, and uploads go to a temp folder."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    monkeypatch.chdir(tmp_path)


@pytest.fixture
def client():
    """A fake browser that calls the API without starting a server."""
    return TestClient(api)


@pytest.fixture
def sent_emails(monkeypatch):
    """Replaces send_email with a recorder, so tests can check who was emailed."""
    sent = []
    monkeypatch.setattr(
        "app.services.document_service.send_email",
        lambda to, subject, body: sent.append((to, subject, body)),
    )
    return sent


@pytest.fixture
def make_user(client):
    """Creates a user (signup, optional role change, login) and returns their details."""
    def _make(name, role="employee"):
        email = f"{name}@test.com"
        r = client.post("/auth/signup", json={
            "first_name": name.title(), "last_name": "Test", "email": email,
            "password": PASSWORD, "confirm_password": PASSWORD})
        assert r.status_code == 201
        if role != "employee":
            with SessionLocal() as db:
                user = db.scalar(select(User).where(User.email == email))
                user.role = role
                db.commit()
        login = client.post("/auth/login", json={"identifier": email, "password": PASSWORD})
        token = login.json()["access_token"]
        return {"email": email, "employee_id": r.json()["employee_id"],
                "headers": {"Authorization": f"Bearer {token}"}}
    return _make


@pytest.fixture
def upload(client):
    """Uploads a small fake PDF as the given user."""
    def _upload(user, title="My Resume", filename="resume.pdf"):
        return client.post("/documents", headers=user["headers"], data={"title": title},
                           files={"file": (filename, b"%PDF-1.4 fake content", "application/pdf")})
    return _upload