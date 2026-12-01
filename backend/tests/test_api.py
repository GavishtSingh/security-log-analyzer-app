"""Integration tests through the REST API and the database."""
from datetime import datetime, timedelta, timezone

import jwt

from app.config import settings


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_login_and_me(client, admin_headers):
    me = client.get("/api/auth/me", headers=admin_headers).json()
    assert me["username"] == "admin" and me["role"] == "ADMIN"


def test_wrong_password_is_rejected(client):
    response = client.post("/api/auth/login", data={"username": "admin", "password": "nope"})
    assert response.status_code == 401


def test_protected_routes_need_a_token(client):
    assert client.get("/api/alerts").status_code == 401
    assert client.get("/api/alerts", headers={"Authorization": "Bearer not-a-token"}).status_code == 401


def test_expired_token_is_rejected(client):
    expired = jwt.encode({"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
                         settings.jwt_secret, algorithm="HS256")
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer " + expired}).status_code == 401


def test_analyst_cannot_use_admin_routes(client, analyst_headers):
    assert client.get("/api/users", headers=analyst_headers).status_code == 403
    assert client.patch("/api/rules/1", headers=analyst_headers, json={"threshold": 3}).status_code == 403


def test_admin_creates_user_with_validation(client, admin_headers):
    ok = client.post("/api/users", headers=admin_headers, json={"username": "nishant", "password": "long-enough-pw"})
    assert ok.status_code == 201 and ok.json()["role"] == "ANALYST"
    assert client.post("/api/users", headers=admin_headers,
                       json={"username": "nishant", "password": "long-enough-pw"}).status_code == 409
    assert client.post("/api/users", headers=admin_headers,
                       json={"username": "x", "password": "short"}).status_code == 422


def test_upload_detects_and_creates_alerts(client, analyst_headers):
    lines = [f"Mar  3 10:00:{i:02d} web01 sshd[1]: Failed password for root from 203.0.113.5 port {i} ssh2"
             for i in range(0, 60, 5)]
    lines.append("not a log line")
    response = client.post("/api/logs/upload", headers=analyst_headers,
                           files={"file": ("auth.log", "\n".join(lines).encode())})
    assert response.status_code == 201, response.text
    body = response.json()["log_file"]
    assert (body["log_format"], body["parsed_count"], body["rejected_count"], body["alert_count"]) == ("syslog", 12, 1, 1)

    alerts = client.get("/api/alerts", headers=analyst_headers).json()
    assert alerts["total"] == 1
    alert = alerts["items"][0]
    assert alert["severity"] == "HIGH" and alert["rule"]["technique"]["id"] == "T1110.001"
    detail = client.get(f"/api/alerts/{alert['id']}", headers=analyst_headers).json()
    assert len(detail["events"]) == 12 and detail["allowed_transitions"] == ["FALSE_POSITIVE", "INVESTIGATING"]


def test_unknown_format_and_empty_file(client, analyst_headers):
    assert client.post("/api/logs/upload", headers=analyst_headers,
                       files={"file": ("x.txt", b"hello\nworld\n")}).status_code == 422
    assert client.post("/api/logs/upload", headers=analyst_headers,
                       files={"file": ("x.txt", b"   \n")}).status_code == 422


def test_upload_size_limit(client, analyst_headers):
    too_big = b"a" * (settings.max_upload_bytes + 1)
    assert client.post("/api/logs/upload", headers=analyst_headers,
                       files={"file": ("big.log", too_big)}).status_code == 413


def test_triage_workflow(client, analyst_headers):
    client.post("/api/simulator/auth", headers=analyst_headers)
    alert_id = client.get("/api/alerts", headers=analyst_headers).json()["items"][0]["id"]
    url = f"/api/alerts/{alert_id}"
    assert client.patch(url, headers=analyst_headers, json={"status": "RESOLVED"}).status_code == 409
    step = client.patch(url, headers=analyst_headers, json={"status": "INVESTIGATING", "notes": "checking source IP"})
    assert step.status_code == 200 and step.json()["allowed_transitions"] == ["FALSE_POSITIVE", "RESOLVED"]
    done = client.patch(url, headers=analyst_headers, json={"status": "RESOLVED"}).json()
    assert done["status"] == "RESOLVED" and done["allowed_transitions"] == []
    assert "NEW -> INVESTIGATING" in done["notes"] and "checking source IP" in done["notes"]


def test_admin_tunes_a_rule(client, admin_headers, analyst_headers):
    rules = client.get("/api/rules", headers=analyst_headers).json()
    brute = next(r for r in rules if r["code"] == "BRUTE_FORCE")
    response = client.patch(f"/api/rules/{brute['id']}", headers=admin_headers, json={"threshold": 50})
    assert response.json()["threshold"] == 50
    assert client.patch(f"/api/rules/{brute['id']}", headers=admin_headers, json={"threshold": 0}).status_code == 422
    client.post("/api/simulator/auth", headers=analyst_headers)
    codes = [a["rule"]["code"] for a in client.get("/api/alerts", headers=analyst_headers).json()["items"]]
    assert "BRUTE_FORCE" not in codes and "PASSWORD_SPRAY" in codes


def test_dashboard_counts(client, analyst_headers):
    client.post("/api/simulator/auth", headers=analyst_headers)
    client.post("/api/simulator/web", headers=analyst_headers)
    data = client.get("/api/dashboard", headers=analyst_headers).json()
    assert data["files"] == 2 and data["alerts"] == 6 and data["open_alerts"] == 6
    assert sum(data["by_severity"].values()) == 6
