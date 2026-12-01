"""Test setup: point the app at a separate test database before it is imported.

Uses TEST_DATABASE_URL from the environment or backend/.env (PostgreSQL), and falls
back to a temporary SQLite file so the suite also runs on machines without PostgreSQL.
"""
import os
import tempfile
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1]


def _dotenv_value(key: str) -> str | None:
    env_file = BACKEND / ".env"
    if not env_file.is_file():
        return None
    for line in env_file.read_text(encoding="utf-8").splitlines():
        if line.startswith(key + "="):
            return line.split("=", 1)[1].strip()
    return None


TEST_DB = os.environ.get("TEST_DATABASE_URL") or _dotenv_value("TEST_DATABASE_URL") \
    or "sqlite:///" + str(Path(tempfile.gettempdir()) / "sla_test.db")
os.environ["DATABASE_URL"] = TEST_DB
os.environ["BCRYPT_ROUNDS"] = "4"          # fast hashing in tests only
os.environ["ADMIN_USERNAME"] = "admin"
os.environ["ADMIN_PASSWORD"] = "admin-test-password"
os.environ["JWT_SECRET"] = "test-secret-key-that-is-long-enough-for-hs256"

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Role, User  # noqa: E402
from app.security import hash_password  # noqa: E402


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    with TestClient(app) as test_client:  # lifespan creates tables, seeds rules and the admin
        with SessionLocal() as db:
            db.add(User(username="analyst", password_hash=hash_password("analyst-password"), role=Role.ANALYST))
            db.commit()
        yield test_client
    Base.metadata.drop_all(engine)


def login(client, username: str, password: str) -> dict:
    response = client.post("/api/auth/login", data={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


@pytest.fixture()
def admin_headers(client):
    return login(client, "admin", "admin-test-password")


@pytest.fixture()
def analyst_headers(client):
    return login(client, "analyst", "analyst-password")
