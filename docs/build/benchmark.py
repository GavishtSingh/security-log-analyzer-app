"""Performance measurements for the report (section 9.4). Writes docs/build/benchmark.json.

Starts its own server on port 8001 against the TEST database (never the demo data), then measures:
ingestion time and throughput, API response times, login time, server memory and CPU.
Run from the repository root with the backend venv:  python docs/build/benchmark.py
"""
import json
import os
import random
import secrets
import statistics
import subprocess
import sys
import time
from pathlib import Path

import httpx
import psutil

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
OUT = Path(__file__).with_name("benchmark.json")
PORT = 8001
REAL_WEB = ROOT.parent / "test_logs" / "web_2025-10-02_access.log"


def dotenv(key):
    for line in (BACKEND / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith(key + "="):
            return line.split("=", 1)[1].strip()
    raise KeyError(key)


def synthetic_auth(lines: int, seed: int = 3) -> bytes:
    rng = random.Random(seed)
    users = ["alice", "bob", "carol", "deploy", "root", "admin", "oracle", "test"]
    out = []
    for i in range(lines):
        sec = i * 2
        stamp = f"Mar  3 {10 + sec // 3600:02d}:{sec // 60 % 60:02d}:{sec % 60:02d}"
        ip = f"203.0.113.{rng.randint(1, 60)}" if rng.random() < 0.6 else f"192.0.2.{rng.randint(1, 40)}"
        kind = rng.random()
        if kind < 0.45:
            msg = f"Failed password for {rng.choice(users)} from {ip} port {rng.randint(1024, 65000)} ssh2"
        elif kind < 0.75:
            msg = f"Accepted publickey for {rng.choice(users)} from {ip} port {rng.randint(1024, 65000)} ssh2"
        else:
            msg = f"pam_unix(sshd:session): session opened for user {rng.choice(users)}(uid=1000) by (uid=0)"
        out.append(f"{stamp} web01 sshd[{rng.randint(100, 9999)}]: {msg}")
    return ("\n".join(out) + "\n").encode()


def pct(values, q):
    values = sorted(values)
    return values[min(len(values) - 1, int(round(q * (len(values) - 1))))]


env = dict(os.environ, DATABASE_URL=dotenv("TEST_DATABASE_URL"), ADMIN_USERNAME="admin",
           ADMIN_PASSWORD=secrets.token_urlsafe(16), JWT_SECRET=secrets.token_urlsafe(48), BCRYPT_ROUNDS="12")
sys.path.insert(0, str(BACKEND))
os.environ.update({"DATABASE_URL": env["DATABASE_URL"]})
from app import models  # noqa: E402,F401
from app.database import Base, engine  # noqa: E402

Base.metadata.drop_all(engine)
server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)], cwd=BACKEND, env=env,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
launcher = psutil.Process(server.pid)
results = {}
try:
    client = httpx.Client(base_url=f"http://127.0.0.1:{PORT}", timeout=300)
    for _ in range(60):
        try:
            if client.get("/api/health").status_code == 200:
                break
        except httpx.HTTPError:
            time.sleep(0.5)
    # On Windows the venv python.exe is a launcher; the server runs in its child process.
    procs = [launcher] + launcher.children(recursive=True)
    proc = max(procs, key=lambda x: x.memory_info().rss)
    idle_rss = proc.memory_info().rss

    login_times = []
    for _ in range(10):
        t = time.perf_counter()
        r = client.post("/api/auth/login", data={"username": "admin", "password": env["ADMIN_PASSWORD"]})
        login_times.append((time.perf_counter() - t) * 1000)
    headers = {"Authorization": "Bearer " + r.json()["access_token"]}
    results["login_ms"] = {"median": statistics.median(login_times), "p95": pct(login_times, 0.95)}

    def upload(name, content, runs=3):
        rows = []
        for _ in range(runs):
            proc.cpu_percent(None)
            t = time.perf_counter()
            r = client.post("/api/logs/upload", headers=headers, files={"file": (name, content)}, data={"year": "2025"})
            wall = time.perf_counter() - t
            cpu = proc.cpu_percent(None)
            body = r.json()
            rows.append({"wall_s": wall, "server_s": body["seconds"], "lines": body["log_file"]["parsed_count"],
                         "alerts": body["log_file"]["alert_count"], "cpu_percent": cpu, "rss": proc.memory_info().rss})
        best = statistics.median(x["wall_s"] for x in rows)
        return {"lines": rows[0]["lines"], "bytes": len(content), "alerts": rows[0]["alerts"], "runs": runs,
                "median_wall_s": best, "lines_per_s": rows[0]["lines"] / best,
                "median_cpu_percent": statistics.median(x["cpu_percent"] for x in rows),
                "peak_rss_mb": max(x["rss"] for x in rows) / 2**20}

    results["ingest_10k_auth"] = upload("synthetic_10k_auth.log", synthetic_auth(10_000))
    results["ingest_real_web"] = upload(REAL_WEB.name, REAL_WEB.read_bytes())

    alert_id = client.get("/api/alerts?limit=1", headers=headers).json()["items"][0]["id"]
    endpoints = {"GET /api/dashboard": "/api/dashboard", "GET /api/alerts (50)": "/api/alerts?limit=50",
                 f"GET /api/alerts/{{id}}": f"/api/alerts/{alert_id}", "GET /api/events (50)": "/api/events?limit=50",
                 "GET /api/events search": "/api/events?q=Failed%20password&limit=50", "GET /api/rules": "/api/rules"}
    latency = {}
    for label, path in endpoints.items():
        times = []
        for _ in range(30):
            t = time.perf_counter()
            assert client.get(path, headers=headers).status_code == 200
            times.append((time.perf_counter() - t) * 1000)
        latency[label] = {"median": statistics.median(times), "p95": pct(times, 0.95), "max": max(times)}
    results["api_ms"] = latency
    results["events_in_db"] = client.get("/api/dashboard", headers=headers).json()["events"]
    results["idle_rss_mb"] = idle_rss / 2**20
    results["final_rss_mb"] = proc.memory_info().rss / 2**20
    results["machine"] = {"cpu": "AMD Ryzen 7 5800H (8 cores, 16 threads)", "ram_gb": 32,
                          "os": "Windows 11", "python": sys.version.split()[0], "database": "PostgreSQL 18.7 (local)"}
finally:
    server.terminate()
    server.wait(timeout=20)
    Base.metadata.drop_all(engine)

OUT.write_text(json.dumps(results, indent=2), encoding="utf-8")
print(json.dumps(results, indent=2))
