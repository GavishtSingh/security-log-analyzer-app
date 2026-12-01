"""Project planning numbers: code size, COCOMO and CPM. Writes docs/build/planning.json.

Run from the repository root:  python docs/build/planning.py
"""
import json
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).with_name("planning.json")


# ---------------------------------------------------------------- size (SLOC, excluding tests)
def js_sloc(path: Path) -> int:
    count, in_block = 0, False
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if in_block:
            if "*/" in s:
                in_block = False
            continue
        if not s or s.startswith("//"):
            continue
        if s.startswith("/*"):
            in_block = "*/" not in s
            continue
        count += 1
    return count


def python_sloc(folder: Path) -> int:
    """SLOC from radon (blank lines, comments and docstrings excluded)."""
    result = subprocess.run([sys.executable, "-m", "radon", "raw", "-s", "-j", str(folder)],
                            capture_output=True, text=True, check=True)
    return sum(item["sloc"] for item in json.loads(result.stdout).values())


backend = python_sloc(ROOT / "backend" / "app")
tests = python_sloc(ROOT / "backend" / "tests")
frontend = sum(js_sloc(p) for p in (ROOT / "frontend" / "src").rglob("*") if p.suffix in (".js", ".jsx", ".css"))
config_files = ["Dockerfile", "docker-compose.yml", "frontend/vite.config.js", "frontend/tailwind.config.js",
                "frontend/postcss.config.js", "frontend/index.html"]
config = sum(js_sloc(ROOT / f) for f in config_files)
delivered = backend + frontend + config
kloc = delivered / 1000

# ---------------------------------------------------------------- COCOMO 81
# Basic COCOMO, organic mode: small team, familiar environment, flexible requirements.
A, B, C, D = 2.4, 1.05, 2.5, 0.38
effort = A * kloc ** B                    # person-months
tdev = C * effort ** D                    # months
staff = effort / tdev                     # average people
productivity = delivered / effort         # SLOC per person-month

# Intermediate COCOMO (organic, a = 3.2) with Boehm's cost-driver multipliers
drivers = [
    ("RELY", "Required reliability", "High", 1.15, "a missed or wrong alert has security impact"),
    ("CPLX", "Product complexity", "High", 1.15, "parsing, sliding windows and a state machine"),
    ("AEXP", "Applications experience", "Low", 1.13, "first SIEM-style tool the team has built"),
    ("MODP", "Modern programming practices", "High", 0.91, "git, code review, automated tests"),
    ("TOOL", "Use of software tools", "High", 0.91, "FastAPI, React, pytest, Docker"),
]
eaf = math.prod(d[3] for d in drivers)
effort_i = 3.2 * kloc ** 1.05 * eaf
tdev_i = 2.5 * effort_i ** 0.38

# ---------------------------------------------------------------- CPM
# Activities follow the subcomponents of the class diagram. Durations in working days.
ACTIVITIES = [
    ("A", "Requirements and UML class design", 5, []),
    ("B", "Database schema: User, LogFile, Event, Alert, Rule, MITRE", 3, ["A"]),
    ("C", "Authentication and roles (User, JWT, bcrypt)", 4, ["B"]),
    ("D", "Parser registry and normalization (LogFile, Event)", 6, ["B"]),
    ("E", "MITRE catalogue and rule settings (MitreTechnique, DetectionRule)", 2, ["B"]),
    ("F", "Detection engine: five sliding-window rules", 7, ["D", "E"]),
    ("G", "Alerts, evidence links and triage (Alert, AlertEvent)", 4, ["F"]),
    ("H", "REST API layer", 4, ["C", "G"]),
    ("I", "React console (9 screens)", 8, ["H"]),
    ("J", "Testing: unit, integration, white and black box", 5, ["H"]),
    ("K", "Docker deployment and documentation", 3, ["I", "J"]),
]
dur = {a: d for a, _, d, _ in ACTIVITIES}
pred = {a: p for a, _, _, p in ACTIVITIES}
order = [a for a, *_ in ACTIVITIES]  # already topological
es, ef = {}, {}
for a in order:
    es[a] = max((ef[p] for p in pred[a]), default=0)
    ef[a] = es[a] + dur[a]
project = max(ef.values())
succ = {a: [b for b in order if a in pred[b]] for a in order}
ls, lf = {}, {}
for a in reversed(order):
    lf[a] = min((ls[s] for s in succ[a]), default=project)
    ls[a] = lf[a] - dur[a]
slack = {a: ls[a] - es[a] for a in order}
critical = [a for a in order if slack[a] == 0]

# All paths from start to end, for the "longest path" table
def paths(node):
    if not succ[node]:
        return [[node]]
    return [[node] + rest for s in succ[node] for rest in paths(s)]

all_paths = sorted(({"path": "-".join(p), "days": sum(dur[x] for x in p)} for p in paths("A")),
                   key=lambda x: -x["days"])

data = {
    "size": {"backend_sloc": backend, "frontend_sloc": frontend, "config_sloc": config,
             "delivered_sloc": delivered, "test_sloc": tests, "kloc": round(kloc, 3)},
    "cocomo_basic": {"mode": "organic", "a": A, "b": B, "c": C, "d": D,
                     "effort_pm": effort, "tdev_months": tdev, "staff": staff, "productivity": productivity},
    "cocomo_intermediate": {"eaf": eaf, "effort_pm": effort_i, "tdev_months": tdev_i, "staff": effort_i / tdev_i,
                            "drivers": [dict(zip(("code", "name", "rating", "multiplier", "reason"), d)) for d in drivers]},
    "cpm": {
        "activities": [{"id": a, "name": n, "days": d, "pred": p, "es": es[a], "ef": ef[a], "ls": ls[a],
                        "lf": lf[a], "slack": slack[a], "critical": slack[a] == 0} for a, n, d, p in ACTIVITIES],
        "project_days": project, "critical_path": critical, "paths": all_paths,
    },
}
OUT.write_text(json.dumps(data, indent=2), encoding="utf-8")

print(f"SLOC backend {backend}, frontend {frontend}, config {config} -> {delivered} delivered ({tests} test lines)")
print(f"Basic COCOMO: E = {effort:.2f} PM, TDEV = {tdev:.2f} months, staff = {staff:.2f}")
print(f"Intermediate: EAF = {eaf:.3f}, E = {effort_i:.2f} PM, TDEV = {tdev_i:.2f} months")
print(f"CPM: {project} days, critical path {'-'.join(critical)}")
for p in all_paths:
    print("  ", p["path"], p["days"])
