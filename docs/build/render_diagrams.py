"""Render docs/diagrams/*.mmd to PNG with Mermaid in Microsoft Edge (Playwright).

Needs: playwright (Python) and a local mermaid.min.js (npm install mermaid@11).
Run:   python docs/build/render_diagrams.py [path/to/mermaid.min.js]
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parents[1]
SRC = DOCS / "diagrams"
OUT = DOCS / "figures"
MERMAID = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"E:\Tools\mermaid-render\node_modules\mermaid\dist\mermaid.min.js")

CONFIG = {
    "startOnLoad": False,
    "theme": "base",
    "securityLevel": "loose",
    "fontFamily": "Segoe UI, Arial, sans-serif",
    "themeVariables": {
        "primaryColor": "#E0F2FE", "primaryBorderColor": "#0369A1", "primaryTextColor": "#0F172A",
        "lineColor": "#334155", "secondaryColor": "#F1F5F9", "tertiaryColor": "#FFFFFF",
        "clusterBkg": "#F8FAFC", "clusterBorder": "#94A3B8", "fontSize": "15px",
        "noteBkgColor": "#FEF9C3", "noteBorderColor": "#CA8A04",
    },
    "flowchart": {"htmlLabels": True, "curve": "basis", "nodeSpacing": 28, "rankSpacing": 40, "padding": 10, "useMaxWidth": False},
    "sequence": {"mirrorActors": False, "messageFontSize": 15, "actorFontSize": 15, "useMaxWidth": False, "actorMargin": 22, "width": 115, "messageMargin": 26, "boxMargin": 6, "noteMargin": 6, "diagramMarginX": 10, "diagramMarginY": 6},
    "er": {"fontSize": 13, "useMaxWidth": False},
    "class": {"useMaxWidth": False},
    "state": {"useMaxWidth": False},
}

with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge")
    page = browser.new_page(device_scale_factor=2, viewport={"width": 2400, "height": 1600})
    page.set_content("<html><body style='margin:0;background:white'><div id='c' style='display:inline-block;padding:16px'></div></body></html>")
    page.add_script_tag(path=str(MERMAID))
    page.evaluate(f"mermaid.initialize({json.dumps(CONFIG)})")
    only = set(sys.argv[2:])
    for i, src in enumerate(sorted(SRC.glob("*.mmd"))):
        if only and src.stem not in only:
            continue
        code = src.read_text(encoding="utf-8")
        page.evaluate("""async ([id, code]) => {
            const { svg } = await mermaid.render(id, code);
            document.getElementById('c').innerHTML = svg;
        }""", [f"d{i}", code])
        page.locator("#c").screenshot(path=str(OUT / f"{src.stem}.png"))
        print("rendered", src.stem)
    browser.close()
