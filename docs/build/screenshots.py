"""Screenshots of the running console (needs the app on :8000 and Microsoft Edge).

Run with a Python that has playwright:  python docs/build/screenshots.py
Credentials come from backend/.env and are never printed.
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)
BASE = "http://localhost:8000"

env = dict(line.split("=", 1) for line in (ROOT / "backend" / ".env").read_text(encoding="utf-8").splitlines()
           if "=" in line and not line.startswith("#"))

PAGES = [
    ("dashboard", "/"),
    ("upload", "/upload"),
    ("alerts", "/alerts"),
    ("alert_detail", "/alerts/5"),
    ("events", "/events?q=Failed%20password"),
    ("rules", "/rules"),
    ("users", "/users"),
    ("files", "/files"),
]

with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge")
    page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
    page.goto(BASE + "/")
    page.screenshot(path=OUT / "login.png")
    page.fill("#username", env["ADMIN_USERNAME"])
    page.fill("#password", env["ADMIN_PASSWORD"])
    page.click("button:has-text('Sign in')")
    page.wait_for_selector("text=Dashboard")
    for name, path in PAGES:
        page.goto(BASE + path)
        page.wait_for_load_state("networkidle")
        if name == "upload":
            page.click("text=Simulate SSH attacks")
            page.wait_for_selector("text=View alerts for this file")
        page.screenshot(path=OUT / f"{name}.png")
        print("saved", name)
    browser.close()
