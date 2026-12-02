"""Lab evaluation 2 slides: dark title slide, light content slides with a dark header band.

Run:  python docs/build/build_deck.py [output.pptx]
"""
import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent
PLAN = json.loads((HERE / "planning.json").read_text(encoding="utf-8"))
LINKS = json.loads((HERE / "links.json").read_text(encoding="utf-8"))
DEFAULT_OUT = DOCS.parents[1] / "outputs" / "SE_Lab_Eval_2" / "SE_Lab_Eval_2_Security_Log_Analyzer.pptx"
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_OUT

BG, NAVY, ACCENT, SUB, MUTED = "F4F6FA", "0F172A", "0F766E", "475569", "64748B"
BORDER, HEAD, RED, GREEN, AMBER = "DDE3EA", "0F172A", "E11D48", "047857", "B45309"
INK, INK2, INK_LINE, TEAL_BRIGHT, ON_INK = "0B1220", "131D30", "22304A", "2DD4BF", "94A3B8"
FONT, MONO = "Segoe UI", "Consolas"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


DY = 0.0  # vertical shift for content below the header band (set per slide by frame())


def rgb(hex_):
    return RGBColor.from_string(hex_)


def text(slide, x, y, w, h, runs, size=12, color=NAVY, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         font=FONT, spacing=None, link=None):
    """runs: str, or list of paragraphs; each paragraph is a str or a list of (text, {opts})."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y + DY), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    paragraphs = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paragraphs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if spacing:
            p.space_after = Pt(spacing)
        parts = para if isinstance(para, list) else [(para, {})]
        for content, opts in parts:
            r = p.add_run()
            r.text = content
            f = r.font
            f.name = opts.get("font", font)
            f.size = Pt(opts.get("size", size))
            f.bold = opts.get("bold", bold)
            f.italic = opts.get("italic", False)
            f.color.rgb = rgb(opts.get("color", color))
    if link:  # link on the whole box: run hyperlinks get underlined, which hides the "_" in URLs
        box.click_action.hyperlink.address = link
    return box


def rect(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE, radius=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y + DY), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = rgb(fill)
    if line:
        s.line.color.rgb = rgb(line)
        s.line.width = Pt(1)
    else:
        s.line.fill.background()
    if radius is not None:
        s.adjustments[0] = radius
    s.shadow.inherit = False
    return s


def card(slide, x, y, w, h, fill="FFFFFF"):
    return rect(slide, x, y, w, h, fill, BORDER, MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.035)


def heading(slide, x, y, w, label, color=ACCENT, size=12.5):
    text(slide, x, y, w, 0.32, label, size=size, bold=True, color=color)


def table(slide, x, y, w, rows, widths, size=10, head_size=10, row_h=0.3, bold_rows=(), color_cells=None,
          mono_cols=(), align_cols=()):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y + DY), Inches(w),
                                   Inches(row_h * len(rows)))
    tbl = shape.table
    for i, cw in enumerate(widths):
        tbl.columns[i].width = Inches(cw)
    for r, row in enumerate(rows):
        tbl.rows[r].height = Inches(row_h)
        for c, value in enumerate(row):
            cell = tbl.cell(r, c)
            cell.margin_left = cell.margin_right = Inches(0.06)
            cell.margin_top = cell.margin_bottom = Inches(0.025)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(HEAD if r == 0 else ("FFFFFF" if r % 2 else "F1F5F9"))
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if c in align_cols else PP_ALIGN.LEFT
            run = p.add_run()
            run.text = str(value)
            f = run.font
            f.size = Pt(head_size if r == 0 else size)
            f.bold = r == 0 or r in bold_rows
            f.name = MONO if (c in mono_cols and r > 0) else FONT
            f.color.rgb = rgb("FFFFFF" if r == 0 else NAVY)
            if color_cells and (r, c) in color_cells:
                f.color.rgb = rgb(color_cells[(r, c)])
                f.bold = True
    return tbl


def picture(slide, path, x, y, w=None, h=None, border=True):
    kwargs = {}
    if w:
        kwargs["width"] = Inches(w)
    if h:
        kwargs["height"] = Inches(h)
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y + DY), **kwargs)
    if border:
        pic.line.color.rgb = rgb(BORDER)
        pic.line.width = Pt(0.75)
    return pic


def notes(slide, body):
    slide.notes_slide.notes_text_frame.text = body


def prompt_badge(slide, x, y, size=0.46):
    """The deck's motif: a terminal prompt in a teal tile."""
    rect(slide, x, y, size, size, ACCENT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.18)
    text(slide, x, y, size, size, ">_", size=size * 26, bold=True, font=MONO, color="FFFFFF",
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def frame(title, subtitle):
    global DY
    DY = 0.0
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = rgb(BG)
    rect(s, 0, 0, 13.333, 1.08, INK)
    prompt_badge(s, 0.8, 0.31)
    text(s, 1.42, 0.17, 11.1, 0.48, title, size=21, bold=True, color="FFFFFF")
    text(s, 1.42, 0.63, 11.1, 0.35, subtitle, size=11, color=ON_INK)
    DY = 0.12  # balances the space above and below the content
    return s


size, cb, ci, cpm = PLAN["size"], PLAN["cocomo_basic"], PLAN["cocomo_intermediate"], PLAN["cpm"]

# ------------------------------------------------------------ 1 title
s = prs.slides.add_slide(BLANK)
s.background.fill.solid()
s.background.fill.fore_color.rgb = rgb(INK)
prompt_badge(s, 0.9, 1.0, size=0.62)
text(s, 1.72, 1.1, 5.5, 0.45, "UCS503  ·  Software Engineering and Testing", size=13, font=MONO, color=TEAL_BRIGHT,
     anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.9, 1.85, 6.6, 1.5, ["Security Log", "Analyzer"], size=46, bold=True, color="FFFFFF")
text(s, 0.9, 3.45, 6.6, 0.8, [[("Lab Evaluation 2", {"bold": True, "color": "FFFFFF"})],
                              "Implementation, Project Planning and Testing"], size=17, color="CBD5E1")

# terminal panel: a real brute-force burst and the alert the app raises for it
card_x, card_y, card_w, card_h = 7.75, 1.0, 4.75, 3.35
rect(s, card_x, card_y, card_w, card_h, INK2, INK_LINE, MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.04)
for i, dot in enumerate(("F43F5E", "F59E0B", "10B981")):
    rect(s, card_x + 0.2 + i * 0.2, card_y + 0.17, 0.11, 0.11, dot, shape=MSO_SHAPE.OVAL)
text(s, card_x + 0.85, card_y + 0.1, 3.5, 0.25, "/var/log/auth.log", size=8.5, font=MONO, color="64748B")
log_lines = [
    ("10:14:01 sshd[2211]: Accepted publickey for deploy from 192.0.2.14", "64748B"),
    ("10:14:02 sshd[2213]: Failed password for root from 203.0.113.7", "FDA4AF"),
    ("10:14:03 sshd[2213]: Failed password for root from 203.0.113.7", "FDA4AF"),
    ("10:14:05 sshd[2213]: Failed password for root from 203.0.113.7", "FDA4AF"),
    ("10:14:06 sshd[2213]: Failed password for root from 203.0.113.7", "FDA4AF"),
    ("10:14:08 sshd[2213]: Failed password for root from 203.0.113.7", "FDA4AF"),
    ("10:14:09 CRON[2230]: session opened for user root by (uid=0)", "64748B"),
]
for i, (line, color) in enumerate(log_lines):
    text(s, card_x + 0.2, card_y + 0.48 + i * 0.29, card_w - 0.3, 0.28, line, size=8, font=MONO, color=color)
rect(s, card_x + 0.2, card_y + 2.62, card_w - 0.4, 0.5, "3B0A1A", "9F1239", MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.2)
text(s, card_x + 0.2, card_y + 2.62, card_w - 0.4, 0.5,
     [[("ALERT  ", {"bold": True, "color": "FB7185"}), ("BRUTE_FORCE · T1110.001 · MEDIUM", {"color": "FFE4E6"})]],
     size=10, font=MONO, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

text(s, 0.9, 4.95, 6, 0.3, "PROJECT GROUP MEMBERS", size=10.5, bold=True, color=TEAL_BRIGHT)
members = [("Gavisht Singh", "1024030358"), ("Kartikeya Khullar", "1024030355"), ("Nishant Bimra", "1024030354")]
for i, (name, roll) in enumerate(members):
    x = 0.9 + i * 3.92
    rect(s, x, 5.35, 3.68, 1.0, INK2, INK_LINE, MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08)
    text(s, x + 0.25, 5.45, 3.3, 0.45, name, size=16, bold=True, color="FFFFFF", anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.25, 5.87, 3.3, 0.35, f"Roll No. {roll}", size=11.5, font=MONO, color=ON_INK)
text(s, 0.9, 6.7, 11.6, 0.35, "Continues the Lab Evaluation 1 presentation: feasibility, requirements, UML design and SDLC model.",
     size=11, color="64748B")
notes(s, "Nishant: Good morning. We are presenting the second evaluation of our Security Log Analyzer. "
         "In the first evaluation we showed the requirements, the UML design and the incremental model. "
         "Today: the running application, project planning with COCOMO and CPM, and white-box and black-box testing.")

# ------------------------------------------------------------ 2 code and demo
s = frame("Running Application: Code and Demo",
          "The increment promised in Lab Evaluation 1, built and running: FastAPI + React + PostgreSQL")
picture(s, DOCS / "screenshots" / "dashboard.png", 0.8, 1.3, w=7.2)
text(s, 0.8, 5.84, 7.2, 0.3, "SOC console dashboard: alerts by severity, MITRE ATT&CK techniques, top source IPs",
     size=9.5, color=MUTED, align=PP_ALIGN.CENTER)
for i, (value, label) in enumerate([(f"{size['delivered_sloc']:,}", "lines of code"),
                                    (LINKS["tests_total"], "automated tests, all passing"),
                                    ("8 / 8", "functional requirements built")]):
    x = 0.8 + i * 2.45
    card(s, x, 6.17, 2.3, 0.78)
    text(s, x + 0.12, 6.2, 0.95, 0.72, value, size=19, bold=True, color=ACCENT, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 1.05, 6.2, 1.2, 0.72, label, size=10, color=SUB, anchor=MSO_ANCHOR.MIDDLE)

card(s, 8.25, 1.3, 4.28, 5.65)
heading(s, 8.5, 1.45, 3.9, "Source code (GitHub)")
text(s, 8.5, 1.78, 3.95, 0.35, LINKS["github"], size=10.5, bold=True, color=NAVY, link="https://" + LINKS["github"])
heading(s, 8.5, 2.22, 3.9, "Demo video (1 minute)")
video_ok = LINKS["video"].startswith("http")
if video_ok:
    text(s, 8.5, 2.53, 3.95, 0.45, LINKS["video"], size=8.5, font=MONO, color=NAVY, link=LINKS["video"])
else:
    text(s, 8.5, 2.55, 3.9, 0.35, LINKS["video"], size=11.5, bold=True, color=AMBER)
heading(s, 8.5, 3.05, 3.9, "What the video shows")
steps = [
    ("Sign in", "JWT login, Admin and Analyst roles (FR-1)"),
    ("Upload a log", "format detected, every line normalized (FR-2 to FR-4)"),
    ("Alerts", "5 sliding-window rules, MITRE ATT&CK technique, raw evidence (FR-5 to FR-7)"),
    ("Triage", "NEW → INVESTIGATING → RESOLVED, with notes (FR-8)"),
]
for i, (head, body) in enumerate(steps):
    y = 3.4 + i * 0.62
    rect(s, 8.5, y + 0.04, 0.32, 0.32, ACCENT, shape=MSO_SHAPE.OVAL)
    text(s, 8.5, y + 0.04, 0.32, 0.32, str(i + 1), size=10.5, bold=True, color="FFFFFF", align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)
    text(s, 8.95, y, 3.5, 0.6, [[(head + ": ", {"bold": True}), (body, {"color": SUB})]], size=10.5)
heading(s, 8.5, 5.95, 3.9, "Stack", size=11)
text(s, 8.5, 6.25, 3.9, 0.6, "Python 3.13, FastAPI, SQLAlchemy, PostgreSQL 18, React, Tailwind CSS, pytest, Docker",
     size=10, color=SUB)
notes(s, "Nishant (1 minute, video): This is the application from the design we showed last time. "
         "Play the one-minute video: sign in, upload an auth.log, the format is detected and every line normalized, "
         "the five rules raise alerts with the MITRE technique and the raw lines as evidence, and the analyst moves "
         "an alert from NEW to INVESTIGATING to RESOLVED. The code is on GitHub at the link shown. "
         "Gavisht will now explain how we planned the effort and the schedule.")

# ------------------------------------------------------------ 3 COCOMO
s = frame("Cost Estimation: Basic COCOMO",
          "Effort and development time estimated from delivered source lines (KLOC), organic mode")
card(s, 0.8, 1.3, 3.75, 5.6)
heading(s, 1.0, 1.42, 3.4, "1. Size of the delivered code")
table(s, 1.0, 1.82, 3.35, [
    ["Part", "SLOC"],
    ["Backend (Python)", f"{size['backend_sloc']:,}"],
    ["Frontend (React, CSS)", f"{size['frontend_sloc']:,}"],
    ["Config and deployment", f"{size['config_sloc']:,}"],
    ["Total delivered", f"{size['delivered_sloc']:,}"],
], [2.3, 1.05], size=10.5, row_h=0.36, bold_rows=(4,), align_cols=(1,))
text(s, 1.0, 3.75, 3.4, 0.4, [[("KLOC = ", {}), (f"{size['kloc']:.2f}", {"bold": True, "color": ACCENT})]], size=15)
text(s, 1.0, 4.2, 3.4, 1.0, f"Counted without blank lines, comments and the {size['test_sloc']} lines of test code "
                            "(radon for Python).", size=9.5, color=MUTED)
heading(s, 1.0, 4.95, 3.4, "Why organic mode?")
text(s, 1.0, 5.28, 3.4, 1.5, ["Small team of 3, under 50 KLOC", "Familiar tools: Python and web development",
                              "Flexible requirements, no hard real-time limits"], size=10.5, color=SUB, spacing=3)

card(s, 4.75, 1.3, 4.25, 5.6)
heading(s, 4.95, 1.42, 3.9, "2. Formulas (Boehm, 1981)")
table(s, 4.95, 1.82, 3.85, [
    ["Mode", "a", "b", "c", "d"],
    ["Organic", "2.4", "1.05", "2.5", "0.38"],
    ["Semi-detached", "3.0", "1.12", "2.5", "0.35"],
    ["Embedded", "3.6", "1.20", "2.5", "0.32"],
], [1.45, 0.6, 0.6, 0.6, 0.6], size=10, row_h=0.32, bold_rows=(1,), align_cols=(1, 2, 3, 4),
      color_cells={(1, 0): ACCENT})
formulas = [
    ("Effort", "E = a × (KLOC)^b", f"= 2.4 × {size['kloc']:.2f}^1.05 = {cb['effort_pm']:.2f} person-months"),
    ("Time", "D = c × (E)^d", f"= 2.5 × {cb['effort_pm']:.2f}^0.38 = {cb['tdev_months']:.2f} months"),
    ("Staff", "P = E / D", f"= {cb['effort_pm']:.2f} / {cb['tdev_months']:.2f} = {cb['staff']:.2f} people"),
    ("Productivity", "SLOC / E", f"= {size['delivered_sloc']:,} / {cb['effort_pm']:.2f} = {cb['productivity']:.0f} SLOC per PM"),
]
for i, (label, formula, value) in enumerate(formulas):
    y = 3.25 + i * 0.88
    text(s, 4.95, y, 3.9, 0.3, [[(label + ":  ", {"bold": True, "color": SUB}), (formula, {"font": MONO, "bold": True})]],
         size=11.5)
    text(s, 4.95, y + 0.33, 3.9, 0.35, value, size=11, font=MONO, color=ACCENT)

card(s, 9.2, 1.3, 3.33, 5.6)
heading(s, 9.4, 1.42, 3.0, "3. Result")
for i, (value, unit) in enumerate([(f"{cb['effort_pm']:.2f}", "person-months of effort"),
                                    (f"{cb['tdev_months']:.2f}", "months nominal schedule"),
                                    (f"{cb['staff']:.2f}", "people on average")]):
    y = 1.82 + i * 0.78
    text(s, 9.4, y, 1.3, 0.65, value, size=24, bold=True, color=ACCENT, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 10.7, y, 1.75, 0.65, unit, size=10.5, color=SUB, anchor=MSO_ANCHOR.MIDDLE)
heading(s, 9.4, 4.25, 3.0, "Check against our plan", color=NAVY, size=11.5)
text(s, 9.4, 4.58, 3.0, 1.2, [
    [("With 3 members: ", {"bold": True}), (f"{cb['effort_pm']:.2f} ÷ 3 ≈ {cb['effort_pm'] / 3:.1f} months ≈ "
                                             f"{cpm['project_days']} working days, the same length as the CPM schedule.",
                                             {"color": SUB})]], size=10.5)
text(s, 9.4, 5.62, 3.0, 1.2, [[("Intermediate COCOMO ", {"bold": True}),
                               (f"with 5 cost drivers (EAF {ci['eaf']:.2f}) gives {ci['effort_pm']:.1f} PM, "
                                "a cautious upper bound. Details in the report.", {"color": MUTED})]], size=9.5)
notes(s, f"Gavisht: To estimate effort we used Basic COCOMO. The delivered code is {size['delivered_sloc']:,} lines, "
         f"so KLOC is {size['kloc']:.2f}. We chose organic mode: a small team, familiar technology and flexible requirements. "
         f"Effort is 2.4 times KLOC to the power 1.05, which gives {cb['effort_pm']:.2f} person-months. "
         f"Development time is 2.5 times effort to the power 0.38, {cb['tdev_months']:.2f} months, with about "
         f"{cb['staff']:.1f} people. With three of us that is about two months, or {cpm['project_days']} working days, "
         "which matches the schedule on the next slide.")

# ------------------------------------------------------------ 4 CPM
s = frame("Project Scheduling: AoN Network and Critical Path",
          "Activities follow the subcomponents of the class diagram; forward and backward pass give ES, EF, LS, LF and slack")
picture(s, DOCS / "figures" / "aon.png", 0.8, 1.3, w=8.95)
card(s, 9.95, 1.3, 2.58, 3.6)
heading(s, 10.12, 1.42, 2.3, "Critical path", color=RED)
text(s, 10.12, 1.78, 2.3, 0.7, " → ".join(cpm["critical_path"]), size=13, bold=True, color=RED)
text(s, 10.12, 2.5, 2.3, 0.5, [[(f"{cpm['project_days']}", {"size": 26, "bold": True, "color": NAVY}),
                               ("  working days", {"color": SUB, "size": 11})]], size=11)
slack_items = [a for a in cpm["activities"] if a["slack"]]
text(s, 10.12, 3.15, 2.3, 1.7, [[("Slack: ", {"bold": True})]] +
     [[(f"{a['id']}  ", {"bold": True}), (f"{a['slack']} days", {"color": SUB})] for a in slack_items], size=10.5)
text(s, 10.12, 3.95, 2.35, 0.85, [[("ES = max(EF of preds)", {})], [("LF = min(LS of succs)", {})],
                               [("Slack = LS − ES", {})]], size=9, font=MONO, color=MUTED)
rows = [["ID", "Activity (class-diagram subcomponent)", "Days", "After"]]
for a in cpm["activities"]:
    rows.append([a["id"], a["name"], str(a["days"]), ", ".join(a["pred"]) or "—"])
left, right = rows[:7], [rows[0]] + rows[7:]
crit = set(cpm["critical_path"])
for (rws, x) in ((left, 0.8), (right, 6.72)):
    colors = {(r, 0): RED for r, row in enumerate(rws) if r and row[0] in crit}
    table(s, x, 5.18, 5.82, rws, [0.4, 4.17, 0.55, 0.7], size=8.5, head_size=8.5, row_h=0.26, color_cells=colors,
          align_cols=(0, 2, 3))
notes(s, f"Gavisht: We split the work into eleven activities that follow the classes of our class diagram, "
         "for example D is the parser registry for LogFile and Event, F the detection engine, G the Alert and AlertEvent classes. "
         "This is the activity-on-node network. The forward pass gives the earliest start and finish, the backward pass the latest. "
         f"Activities with zero slack form the critical path, A B D F G H I K, {cpm['project_days']} working days. "
         "Authentication has 13 days of slack, the MITRE catalogue 4 and testing 3, so delays there do not move the end date. "
         "Kartikeya will now show how we tested the code.")

# ------------------------------------------------------------ 5 white box
s = frame("White-Box Testing: Control Flow Graph and Cyclomatic Complexity",
          "Function under test: brute_force_severity() in backend/app/detection.py, which sets the severity of every brute-force alert")
code = [
    ("66", "if threshold < 1:", "1"),
    ("67", "    raise ValueError(...)", "2"),
    ("68", "if failures < 0:", "3"),
    ("69", "    raise ValueError(...)", "4"),
    ("70", "if failures < threshold:", "5"),
    ("71", "    return None", "6"),
    ("72", "if failures < 2 * threshold:", "7"),
    ("73", "    return MEDIUM", "8"),
    ("74", "if failures < 4 * threshold:", "9"),
    ("75", "    return HIGH", "10"),
    ("76", "return CRITICAL", "11"),
]
rect(s, 0.8, 1.3, 4.15, 4.45, INK, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.03)
text(s, 0.98, 1.38, 3.9, 0.32, "def brute_force_severity(failures, threshold=5):", size=9.5, font=MONO, color=TEAL_BRIGHT)
for i, (ln, src, node) in enumerate(code):
    y = 1.72 + i * 0.355
    text(s, 0.95, y, 0.35, 0.3, ln, size=9, font=MONO, color="64748B")
    text(s, 1.3, y, 3.0, 0.3, src, size=10, font=MONO, color="E2E8F0")
    rect(s, 4.45, y + 0.03, 0.34, 0.25, ACCENT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.3)
    text(s, 4.45, y + 0.03, 0.34, 0.25, node, size=8.5, bold=True, color="FFFFFF", align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)
card(s, 0.8, 5.88, 4.15, 1.07)
text(s, 0.98, 5.95, 3.85, 0.95, [
    [("V(G) = E − N + 2 = 16 − 12 + 2 = ", {}), ("6", {"bold": True, "color": ACCENT})],
    [("V(G) = P + 1 = 5 decisions + 1 = ", {}), ("6", {"bold": True, "color": ACCENT})],
    [("V(G) = regions = ", {}), ("6", {"bold": True, "color": ACCENT}),
     ("   (radon tool also reports 6)", {"color": MUTED, "font": FONT, "size": 9})],
], size=10.5, font=MONO, spacing=2)
picture(s, DOCS / "figures" / "cfg.png", 5.12, 1.3, h=5.55)
rows = [["Path", "Nodes", "Input (failures, t)", "Expected", "Result"],
        ["P1", "1-2-12", "(3, 0)", "ValueError", "Pass"],
        ["P2", "1-3-4-12", "(−1, 5)", "ValueError", "Pass"],
        ["P3", "1-3-5-6-12", "(3, 5)", "None", "Pass"],
        ["P4", "1-3-5-7-8-12", "(7, 5)", "MEDIUM", "Pass"],
        ["P5", "1-3-5-7-9-10-12", "(15, 5)", "HIGH", "Pass"],
        ["P6", "1-3-5-7-9-11-12", "(25, 5)", "CRITICAL", "Pass"]]
heading(s, 9.85, 1.3, 2.7, "6 independent paths = 6 test cases", color=NAVY, size=11)
table(s, 9.85, 1.68, 2.68, [[r[0], r[1], r[2]] for r in rows], [0.42, 1.34, 0.92], size=8.5, head_size=8.5, row_h=0.36,
      mono_cols=(1, 2))
table(s, 9.85, 4.38, 2.68, [[r[0], r[3], r[4]] for r in rows], [0.42, 1.36, 0.9], size=8.5, head_size=8.5, row_h=0.3,
      color_cells={(r, 2): GREEN for r in range(1, 7)})
text(s, 9.85, 6.55, 2.7, 0.4, "tests/test_brute_force_severity.py", size=8, font=MONO, color=MUTED)
notes(s, "Kartikeya: For white-box testing we took brute_force_severity, the function that decides how serious a "
         "brute-force alert is. Each statement becomes a node: five decisions and six exits, twelve nodes and sixteen edges. "
         "Cyclomatic complexity is E minus N plus 2, sixteen minus twelve plus two, which is six. Counting decisions plus one "
         "also gives six, and the radon tool reports six as well. So there are six independent paths, and we wrote one test "
         "case for each path. All six pass.")

# ------------------------------------------------------------ 6 black box
s = frame("Black-Box Testing: Equivalence Partitioning and Boundary Values",
          "Same function, tested only from its specification: failures ≥ 0 and threshold ≥ 1 (default 5)")
heading(s, 0.8, 1.3, 6, "Equivalence partitioning (threshold = 5)")
ecp = [["Class", "Input condition", "Test value", "Expected", "Result"],
       ["EC1 (invalid)", "failures < 0", "−5", "ValueError", "Pass"],
       ["EC2", "0 ≤ failures ≤ 4", "2", "None (no alert)", "Pass"],
       ["EC3", "5 ≤ failures ≤ 9", "7", "MEDIUM", "Pass"],
       ["EC4", "10 ≤ failures ≤ 19", "15", "HIGH", "Pass"],
       ["EC5", "failures ≥ 20", "50", "CRITICAL", "Pass"],
       ["EC6 (invalid)", "threshold < 1", "t = −3", "ValueError", "Pass"],
       ["EC7 (invalid)", "failures not a number", "\"ten\"", "TypeError", "Pass"]]
table(s, 0.8, 1.68, 5.95, ecp, [1.2, 1.75, 0.95, 1.35, 0.7], size=10, head_size=10, row_h=0.39,
      color_cells={(r, 4): GREEN for r in range(1, 8)}, mono_cols=(2,))
heading(s, 7.0, 1.3, 5.5, "Boundary value analysis (threshold = 5)")
bva = [["Boundary", "Values tested", "Expected"],
       ["Lower limit 0", "−1  |  0, 1", "ValueError  |  None"],
       ["Alert starts at 5", "3, 4  |  5, 6", "None  |  MEDIUM"],
       ["HIGH starts at 10", "8, 9  |  10, 11", "MEDIUM  |  HIGH"],
       ["CRITICAL starts at 20", "18, 19  |  20, 21", "HIGH  |  CRITICAL"],
       ["threshold lower limit 1", "t = 0  |  t = 1, 2", "ValueError  |  valid"]]
table(s, 7.0, 1.68, 5.53, bva, [1.75, 1.7, 2.08], size=10, head_size=10, row_h=0.39, mono_cols=(1,))
text(s, 7.0, 4.12, 5.5, 0.55, "Each boundary is tested just below and just at/above it (min−1, min, min+1, max−1, max). "
                              "failures has no upper limit, so the top class is open-ended.", size=9.5, color=MUTED)
card(s, 0.8, 5.0, 11.73, 1.55)
for i, (value, label, color) in enumerate([("7", "equivalence classes (4 valid, 3 invalid)", ACCENT),
                                            ("18", "boundary values tested", ACCENT),
                                            (LINKS["bb_wb_tests"], "test cases for this function, all passing", GREEN),
                                            ("0", "defects found in this function", NAVY)]):
    x = 1.05 + i * 2.9
    text(s, x, 5.2, 2.7, 0.75, value, size=34, bold=True, color=color)
    text(s, x, 5.95, 2.6, 0.8, label, size=10.5, color=SUB)
notes(s, "Kartikeya: For black-box testing we ignore the code and use only the specification. "
         "Failures can be negative, which is invalid, or fall into four valid classes: no alert, medium, high and critical. "
         "Threshold below one and a non-number are also invalid. One value from each class gives seven test cases. "
         "For boundary values we test both sides of every edge: minus one and zero, four and five, nine and ten, "
         "nineteen and twenty, and threshold zero and one. "
         f"Together with the white-box paths that is {LINKS['bb_wb_tests']} automated test cases for this function, and all of them pass. "
         f"Across the whole project there are {LINKS['tests_total']} automated tests. Thank you.")

OUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(OUT)
print("saved", OUT)
