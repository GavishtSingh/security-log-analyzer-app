r"""Build the Software Engineering and Testing (UCS503) project report (.docx) in the prescribed structure.

Run (from se-app, with a Python that has python-docx):
    python docs/build/build_report.py
Then docs/build/finalize_report.py updates the TOC and lists in Word and exports the PDF.
"""
import json
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent
FIG = DOCS / "figures"
SHOT = DOCS / "screenshots"
OUT = DOCS.parents[1] / "outputs" / "SE_Lab_Eval_2" / "SE_Project_Report_Security_Log_Analyzer.docx"
PLAN = json.loads((HERE / "planning.json").read_text(encoding="utf-8"))
BENCH = json.loads((HERE / "benchmark.json").read_text(encoding="utf-8"))
LINKS = json.loads((HERE / "links.json").read_text(encoding="utf-8"))
SIZE, CB, CI, CPM = PLAN["size"], PLAN["cocomo_basic"], PLAN["cocomo_intermediate"], PLAN["cpm"]
FONT = "Times New Roman"
counter = {"Figure": 0, "Table": 0}

doc = Document()
section = doc.sections[0]
section.page_width, section.page_height = Mm(210), Mm(297)
for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(section, side, Inches(1))


# ------------------------------------------------------------------ styles
def set_font(obj, size=None, bold=None, italic=None, color=RGBColor(0, 0, 0)):
    font = obj.font
    font.name = FONT
    rpr = obj.element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(attr), FONT)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        if fonts.get(qn(attr)) is not None:
            del fonts.attrib[qn(attr)]
    if size:
        font.size = Pt(size)
    if bold is not None:
        font.bold = bold
    if italic is not None:
        font.italic = italic
    if color is not None:
        font.color.rgb = color


normal = doc.styles["Normal"]
set_font(normal, 12)
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
normal.paragraph_format.space_after = Pt(6)
for name, size in (("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 12)):
    st = doc.styles[name]
    set_font(st, size, bold=True, italic=False)
    st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    st.paragraph_format.space_before = Pt(12 if size < 16 else 0)
    st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.line_spacing = 1.15
    st.paragraph_format.keep_with_next = True
cap = doc.styles["Caption"]
set_font(cap, 11, bold=False, italic=True)
cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
cap.paragraph_format.space_after = Pt(10)
cap.paragraph_format.line_spacing = 1.15
st = doc.styles["List Bullet"]
set_font(st, 12)
st.paragraph_format.line_spacing = 1.5
st.paragraph_format.space_after = Pt(2)
st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


# ------------------------------------------------------------------ helpers
def field(paragraph, instruction, placeholder=""):
    def char(kind):
        run = paragraph.add_run()
        el = OxmlElement("w:fldChar")
        el.set(qn("w:fldCharType"), kind)
        run._r.append(el)
    char("begin")
    run = paragraph.add_run()
    text = OxmlElement("w:instrText")
    text.set(qn("xml:space"), "preserve")
    text.text = f" {instruction} "
    run._r.append(text)
    char("separate")
    paragraph.add_run(placeholder)
    char("end")


def add_rich(p, text):
    """**bold** and `code` spans."""
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
        if not part:
            continue
        if part.startswith("**"):
            p.add_run(part[2:-2]).bold = True
        elif part.startswith("`"):
            r = p.add_run(part[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(10.5)
        else:
            p.add_run(part)


def para(text="", align=None, size=None, bold=False, italic=False, space_after=None, keep=False):
    p = doc.add_paragraph()
    if text:
        add_rich(p, text)
    if align is not None:
        p.alignment = align
    for r in p.runs:
        if size:
            r.font.size = Pt(size)
        if bold:
            r.bold = True
        if italic:
            r.italic = True
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    if keep:
        p.paragraph_format.keep_with_next = True
    return p


def bullets(items, numbered=False):
    for number, item in enumerate(items, start=1):
        if numbered:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.35)
            p.paragraph_format.first_line_indent = Inches(-0.3)
            p.paragraph_format.space_after = Pt(2)
            p.add_run(f"{number}.\t")
        else:
            p = doc.add_paragraph(style="List Bullet")
        if isinstance(item, tuple):
            p.add_run(item[0]).bold = True
            add_rich(p, item[1])
        else:
            add_rich(p, item)


def chapter(title):
    h = doc.add_heading(title, level=1)
    h.paragraph_format.page_break_before = True


def h2(text):
    doc.add_heading(text, level=2)


def h3(text):
    doc.add_heading(text, level=3)


def caption(kind, text):
    counter[kind] += 1
    p = doc.add_paragraph(style="Caption")
    p.add_run(f"{kind} ")
    field(p, f"SEQ {kind} \\* ARABIC", str(counter[kind]))
    p.add_run(f": {text}")
    if kind == "Table":
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(4)
    return counter[kind]


def figure(path, text, width=6.2, height=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.line_spacing = 1.0
    kwargs = {"height": Inches(height)} if height else {"width": Inches(width)}
    p.add_run().add_picture(str(path), **kwargs)
    return caption("Figure", text)


def next_figure():
    return counter["Figure"] + 1


def next_table():
    return counter["Table"] + 1


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def table(text, headers, rows, widths, size=10, center_cols=()):
    caption("Table", text)
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    data = [headers] + [[str(v) for v in r] for r in rows]
    for r_index, values in enumerate(data):
        cells = t.rows[0].cells if r_index == 0 else t.add_row().cells
        for c_index, value in enumerate(values):
            cell = cells[c_index]
            cell.width = Inches(widths[c_index])
            if r_index == 0:
                shade(cell, "DCE6F2")
            p = cell.paragraphs[0]
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.space_before = Pt(1)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_index in center_cols else WD_ALIGN_PARAGRAPH.LEFT
            add_rich(p, value)
            for run in p.runs:
                run.font.size = Pt(size)
                if r_index == 0:
                    run.bold = True
    tr_pr = t.rows[0]._tr.get_or_add_trPr()
    hdr = OxmlElement("w:tblHeader")
    hdr.set(qn("w:val"), "true")
    tr_pr.append(hdr)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def code_block(lines):
    for line in lines:
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.left_indent = Inches(0.3)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(line if line else " ")
        r.font.name = "Consolas"
        r.font.size = Pt(9.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def orientation(landscape):
    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    if landscape:
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width, sec.page_height = Mm(297), Mm(210)
    else:
        sec.orientation = WD_ORIENT.PORTRAIT
        sec.page_width, sec.page_height = Mm(210), Mm(297)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Inches(1))
    return sec


def ms(x):
    return f"{x:.0f} ms" if x >= 10 else f"{x:.1f} ms"


# ------------------------------------------------------------------ cover
for _ in range(2):
    para("")
para("Thapar Institute of Engineering and Technology, Patiala", align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True)
para("Department of Computer Engineering (COE)", align=WD_ALIGN_PARAGRAPH.CENTER, size=13)
para("")
para("Software Engineering and Testing (UCS503)", align=WD_ALIGN_PARAGRAPH.CENTER, size=14)
para("Project Report", align=WD_ALIGN_PARAGRAPH.CENTER, size=14)
para("Security Log Analyzer: A Web Application for Log Ingestion, Rule-Based Threat Detection and Alert Triage",
     align=WD_ALIGN_PARAGRAPH.CENTER, size=20, bold=True)
para("")
para("Submitted by", align=WD_ALIGN_PARAGRAPH.CENTER, italic=True)
members = [("Gavisht Singh", "1024030358"), ("Kartikeya Khullar", "1024030355"), ("Nishant Bimra", "1024030354")]
cover = doc.add_table(rows=1, cols=2)
cover.alignment = WD_TABLE_ALIGNMENT.CENTER
cover.style = "Table Grid"
for i, h in enumerate(("Student Name", "Roll Number")):
    cover.rows[0].cells[i].text = h
    shade(cover.rows[0].cells[i], "DCE6F2")
for name, roll in members:
    cells = cover.add_row().cells
    cells[0].text, cells[1].text = name, roll
for row in cover.rows:
    for cell in row.cells:
        cell.width = Inches(2.6)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.15
        for r in p.runs:
            r.font.size = Pt(12)
            r.bold = row is cover.rows[0]
para("")
para("Under the supervision of", align=WD_ALIGN_PARAGRAPH.CENTER, italic=True)
para(LINKS["supervisor"], align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True)
para("")
para("Department of Computer Engineering (COE)", align=WD_ALIGN_PARAGRAPH.CENTER)
para("Thapar Institute of Engineering and Technology, Patiala, Punjab, India", align=WD_ALIGN_PARAGRAPH.CENTER)
para("December 2026", align=WD_ALIGN_PARAGRAPH.CENTER)

# ------------------------------------------------------------------ abstract
h = doc.add_paragraph()
h.paragraph_format.page_break_before = True
h.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = h.add_run("Abstract")
r.bold, r.font.size = True, Pt(16)
para("Security teams still read server logs by hand or pay for commercial SIEM products that small teams cannot afford. "
     "This project designs, builds and tests the Security Log Analyzer, a web application that ingests Linux auth.log and "
     "syslog files, Apache/Nginx access logs and JSON logs, recognises the format automatically, normalizes every line "
     "into one event schema, and runs five sliding-window detection rules: SSH brute force, password spraying, web "
     "401/403/404 scanning, suspicious sudo use, and a successful login after repeated failures. Each alert carries the "
     "raw log lines as evidence, a MITRE ATT&CK technique and a recommended response, and moves through a triage "
     "workflow (NEW, INVESTIGATING, RESOLVED or FALSE_POSITIVE). The system uses FastAPI, SQLAlchemy and PostgreSQL on "
     "the server and a React console in the browser, with JWT authentication and Administrator and Analyst roles. "
     f"It was developed with the incremental model. Basic COCOMO estimates {CB['effort_pm']:.2f} person-months for its "
     f"{SIZE['delivered_sloc']:,} delivered lines, and the CPM schedule takes {CPM['project_days']} working days. "
     f"Testing comprises {LINKS['tests_total']} automated unit, integration and API tests, system and acceptance "
     "testing in the browser, and white-box (control flow graph, cyclomatic complexity 6) and black-box (equivalence "
     "partitioning and boundary value analysis) testing of the severity function. A 10,000-line log is analysed in "
     f"{BENCH['ingest_10k_auth']['median_wall_s']:.2f} s and every API read responds in under 100 ms.")
para("Keywords: log analysis, SIEM, incremental model, COCOMO, CPM, cyclomatic complexity, boundary value analysis, "
     "FastAPI, React, MITRE ATT&CK", italic=True)

# ------------------------------------------------------------------ contents and lists
for name in ("TOC 1", "TOC 2", "Table of Figures"):
    try:
        st_toc = doc.styles[name]
    except KeyError:
        from docx.enum.style import WD_STYLE_TYPE
        st_toc = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    set_font(st_toc, 12)
    st_toc.paragraph_format.line_spacing = 1.15
    st_toc.paragraph_format.space_after = Pt(2)
for title_text, instruction, new_page in (("Table of Contents", 'TOC \\o "1-2" \\h \\z \\u', True),
                                          ("List of Figures", 'TOC \\h \\z \\c "Figure"', True),
                                          ("List of Tables", 'TOC \\h \\z \\c "Table"', True)):
    h = doc.add_paragraph()
    h.paragraph_format.page_break_before = new_page
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = h.add_run(title_text)
    r.bold, r.font.size = True, Pt(16)
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.15
    field(p, instruction, "Right-click and choose Update Field.")

# ================================================================== Chapter 1
chapter("Chapter 1: Introduction")
h2("1.1 Project Background")
para("Every server keeps a record of what happens to it. A Linux machine writes logins, `sudo` commands and service "
     "activity to `auth.log` and `syslog`; a web server such as Apache or Nginx writes one line per HTTP request to its "
     "access log. When an attacker guesses passwords, scans a website for hidden pages or abuses administrator rights, the "
     "evidence is in these files, mixed with thousands of ordinary lines. The application domain of this project is "
     "**security monitoring**: collecting these logs, finding the suspicious events and helping an analyst decide what "
     "to do about them. Large organisations do this in a Security Operations Centre (SOC) with a Security Information "
     "and Event Management (SIEM) product; small teams, colleges and start-ups usually do it by hand, if at all.")
h2("1.2 Problem Statement")
para("Analysts in small teams search raw log files line by line with tools such as `grep`. Each server writes logs in a "
     "different format, so the same question (\"who failed to log in from this address?\") needs a different search per "
     "file. Attacks that only show as a pattern over time, such as twenty failed logins in two minutes or one address "
     "trying many usernames, are easy to miss. There is no shared record of which suspicious events were already "
     "checked, and commercial SIEM products that solve this are too expensive for such teams. The problem is to give "
     "these teams a low-cost tool that reads common log formats, detects the most frequent attack patterns automatically, "
     "explains each alert with evidence and tracks the analyst's decisions.")
h2("1.3 Motivation")
para("Credential attacks and web scanning are among the most common attacks against internet-facing servers, and both "
     "leave clear patterns in logs. Detecting them needs no expensive infrastructure, only consistent parsing and a few "
     "well-chosen rules over time windows. Mapping each alert to the MITRE ATT&CK framework gives analysts a shared "
     "vocabulary and a link to documented responses. The project also gives the team practice in the full software "
     "life cycle: requirements, design, planning, implementation and systematic testing.")
h2("1.4 Project Objectives")
bullets([
    ("Reduce manual processing: ", "an uploaded file is parsed, normalized and checked by all rules automatically, "
                                   "replacing line-by-line searching."),
    ("Improve data accuracy: ", "every log line is either normalized into one schema or listed as rejected with a "
                                "reason; no line is silently dropped."),
    ("Provide automated reporting: ", "alerts include severity, MITRE technique, raw evidence and a recommended response; "
                                      "a dashboard summarises them."),
    ("Reduce processing time: ", "analyse 10,000 log lines in under 5 seconds and answer dashboard queries in under 500 ms."),
    ("Provide role-based access: ", "JWT sign-in with Administrator and Analyst roles; only administrators manage users "
                                    "and tune rules."),
    ("Track decisions: ", "every alert follows the NEW, INVESTIGATING, RESOLVED or FALSE_POSITIVE workflow with notes."),
])
h2("1.5 Scope of the Project")
h3("Included functionality")
bullets([
    "Sign-in with JWT tokens; Administrator and Analyst roles; user management by administrators.",
    "Upload of Linux auth.log/syslog, Apache/Nginx common or combined access logs and JSON-lines logs (up to 10 MB).",
    "Automatic format detection, normalization into one event schema, and reporting of malformed lines.",
    "Five sliding-window detection rules with adjustable thresholds and time windows, mapped to MITRE ATT&CK.",
    "Explainable alerts with evidence, recommended response and a triage workflow with notes.",
    "Dashboard, event search, log file list, and an attack simulator that generates test logs.",
    "Automated tests, and Docker files for deployment with PostgreSQL.",
])
h3("Excluded functionality")
bullets([
    "Real-time collection from servers (agents, syslog forwarding); logs are uploaded as files.",
    "Windows Event Logs, firewall logs and network packet captures.",
    "Correlation across several uploaded files, and machine-learning detection (covered by a separate course project).",
    "Automatic response such as blocking IP addresses; the system recommends actions but does not perform them.",
    "Multi-factor authentication, e-mail notifications and multi-tenant deployment.",
])
h2("1.6 Stakeholders")
table("Stakeholders of the Security Log Analyzer",
      ["Stakeholder", "Role in the system", "Main interest"],
      [["End users: security analysts", "Upload logs, review and triage alerts, search events", "Fewer missed attacks, less manual reading"],
       ["Administrators", "Manage accounts, tune rule thresholds and windows, delete log files", "Control over access and alert volume"],
       ["Managers (SOC lead, IT head)", "Read the dashboard and triage outcomes", "Visibility of open incidents at no licence cost"],
       ["System administrators", "Deploy and maintain the server, database and backups", "Simple deployment, low resource use"],
       ["External systems", "Monitored Linux and web servers that produce the logs; MITRE ATT&CK knowledge base", "Standard log formats; technique references"],
       ["Project team and evaluators", "Build, test and assess the software", "A working, tested and documented system"]],
      [1.7, 2.6, 2.0])
h2("1.7 Assumptions and Constraints")
bullets([
    ("Internet availability: ", "not required at run time; the application, database and MITRE data run locally. "
                                "Internet is needed only to install packages."),
    ("Hardware limitations: ", "the system must run on a student laptop or a small server (2 CPU cores, 2 GB RAM)."),
    ("Development time: ", "one semester, with deliverables at Lab Evaluation 1 (design) and Lab Evaluation 2 (implementation and testing)."),
    ("Budget: ", "zero; only free and open-source software is used."),
    ("Security constraints: ", "logs contain IP addresses and usernames, so the data must stay on the deployment host, "
                               "passwords must be stored only as salted hashes, and every API call except sign-in must be authenticated."),
    ("Data assumptions: ", "classic syslog lines carry no year or timezone; the uploader supplies the year and times are read as UTC."),
])

# ================================================================== Chapter 2
chapter("Chapter 2: Feasibility Study")
h2("2.1 Technical Feasibility")
para("All required technology is mature and freely available. Python with FastAPI provides a typed REST framework with "
     "automatic validation; SQLAlchemy maps the domain classes to PostgreSQL; React with Vite and Tailwind CSS builds a "
     "responsive single-page console; bcrypt and PyJWT provide password hashing and stateless tokens; pytest supports "
     "unit and integration tests. Regular expressions are sufficient to parse the three log formats, and the detection "
     "rules need only sorting and a sliding window, which run in linear time per group. The team already knew Python "
     "and basic web development. The prototype parser from an earlier increment confirmed that the log formats can be "
     "parsed reliably. The project is technically feasible.")
h2("2.2 Economic Feasibility")
para(f"Development cost is the team's effort. Basic COCOMO (Chapter 7) estimates {CB['effort_pm']:.2f} person-months for "
     f"{SIZE['delivered_sloc']:,} delivered lines of code, which three students can supply in about two months of a semester. "
     "There is no licence, hardware or hosting cost during development:")
table("Development and operating costs",
      ["Item", "Choice", "Cost"],
      [["Programming languages, frameworks, libraries", "Python, FastAPI, SQLAlchemy, React, Tailwind CSS", "Free (open source)"],
       ["Database", "PostgreSQL 18", "Free (open source)"],
       ["Development hardware", "Team members' existing laptops", "No new cost"],
       ["Version control and hosting of code", "Git and GitHub (public repository)", "Free"],
       ["Deployment", "Docker on an existing server, or a free-tier cloud VM", "Free to low"],
       ["Commercial alternative (for comparison)", "Splunk, IBM QRadar and similar SIEMs", "Licence fees, typically priced by data volume"]],
      [2.3, 2.6, 1.4])
para("Operating cost is limited to a small server. The application used at most "
     f"{BENCH['ingest_real_web']['peak_rss_mb']:.0f} MB of memory while analysing a 14,413-line log (Section 9.4). "
     "The project is economically feasible.")
h2("2.3 Operational Feasibility")
para("The users are security analysts and administrators who already work with log files. The console follows a familiar "
     "pattern: sign in, upload a file, open the alerts. Each alert explains in plain language why it was raised and shows "
     "the original log lines, so an analyst can verify it without learning a query language. Triage needs one click per "
     "status change. Administrators tune rules through a form instead of editing configuration files. The system fits "
     "the existing way of working (collecting log files) and is operationally feasible.")
h2("2.4 Schedule Feasibility")
para(f"The CPM schedule in Chapter 7 needs {CPM['project_days']} working days, about eight weeks, for the activities after "
     "requirements gathering. A semester has about fourteen teaching weeks, and the design was already complete at Lab "
     "Evaluation 1. The incremental model lets a working subset be shown even if later increments slip. The schedule is feasible.")
h2("2.5 Legal and Ethical Considerations")
bullets([
    ("Personal data: ", "logs contain IP addresses and usernames, which can identify people. The system keeps data on the "
                        "deployment host, restricts access to signed-in users, and lets administrators delete log files. "
                        "Organisations in India must handle such data in line with the Digital Personal Data Protection Act, 2023."),
    ("Authorised use only: ", "the tool must only be used on logs the organisation owns or is authorised to analyse."),
    ("Test data: ", "the attack simulator uses documentation address ranges (RFC 5737: 192.0.2.0/24, 198.51.100.0/24, "
                    "203.0.113.0/24), so generated logs never point at real hosts. Real sample logs used in testing come "
                    "from public research datasets (CAM-LDS, CC BY 4.0; Organization X web logs, MIT licence)."),
    ("Licences: ", "all libraries are open source under permissive licences (MIT, BSD, Apache 2.0, PostgreSQL licence)."),
])
h2("2.6 Feasibility Conclusion")
para("The project is technically, economically, operationally and schedule-wise feasible, and raises no legal or ethical "
     "issue that cannot be handled by access control and authorised use. The team proceeded to development.")

# ================================================================== Chapter 3
chapter("Chapter 3: SDLC Model Selection")
h2("3.1 Candidate SDLC Models")
table("Candidate SDLC models considered",
      ["Model", "How it works", "Fit for this project"],
      [["Waterfall", "Sequential phases; each finishes before the next starts; testing at the end",
        "Poor: integration and testing come last, so a parsing or detection design flaw would be found too late"],
       ["Iterative", "Repeats the whole cycle, refining a complete but rough version each time",
        "Moderate: useful, but each iteration touches every module at once"],
       ["Evolutionary (prototyping)", "Builds prototypes with users until requirements settle",
        "Moderate: requirements were already clear after Lab Evaluation 1"],
       ["Spiral", "Risk-driven cycles of planning, risk analysis, engineering and evaluation",
        "Heavy: the risk-analysis overhead suits large projects more than a semester project"],
       ["Agile (Scrum, XP)", "Short sprints, daily stand-ups, continuous customer feedback",
        "Partial: the ceremony is heavy for three students with fixed evaluation dates and no external customer"],
       ["Incremental", "Overall design first, then the system is delivered in working, tested increments",
        "Good: each module (parsing, detection, console) is a natural increment, and every increment is demonstrable"]],
      [1.4, 2.4, 2.5])
h2("3.2 Selected SDLC Model with Justification")
para("The project uses the **incremental model**, as chosen at Lab Evaluation 1. Requirements and the overall "
     "architecture were fixed first; the system was then built in three increments, each designed, coded and tested "
     "before the next began. The reasons:")
bullets([
    ("Early working software: ", "each increment produced a runnable, tested subsystem."),
    ("Lower schedule risk: ", "if time ran short, the completed increments still formed a working deliverable."),
    ("Continuous verification: ", "automated tests written for each increment were rerun after every later change."),
    ("Modular fit: ", "parsers, detection rules and the user interface map naturally onto separate increments."),
])
h2("3.3 Mapping Project Activities to SDLC")
table("Mapping of SDLC phases to project activities",
      ["SDLC phase", "Project activity", "Output"],
      [["Requirements", "Stakeholder questions, existing-system analysis, log-format study, MITRE ATT&CK study",
        "FR-1 to FR-8, non-functional requirements (Lab Evaluation 1)"],
       ["Design", "Architecture, UML use-case, class, sequence and activity diagrams, DFDs, database design",
        "Design documents (Lab Evaluation 1, Chapter 6)"],
       ["Implementation", "Coding the increments in Python and React", f"{SIZE['delivered_sloc']:,} lines of code on GitHub"],
       ["Testing", "Unit, integration, API, system, acceptance, white-box and black-box testing",
        f"{LINKS['tests_total']} automated tests, test reports (Chapter 9)"],
       ["Deployment", "Local deployment script, Dockerfile and docker-compose.yml", "Running application, release for Lab Evaluation 2"],
       ["Maintenance", "Defect correction found by tests and reviews; dependency updates", "Fixes listed in Section 3.4"]],
      [1.3, 2.9, 2.1])
h2("3.4 SDLC Execution and Evolution")
n = next_figure()
para(f"Figure {n} shows how the incremental model was actually followed.")
figure(FIG / "sdlc.png", "Incremental development as carried out in this project", width=4.8)
table("Increments delivered",
      ["Increment", "Delivered", "Tested by"],
      [["0. Requirements and design", "Feasibility study, FR-1 to FR-8, NFRs, UML and DFD design, SDLC choice",
        "Review at Lab Evaluation 1"],
       ["1. Parsing and normalization", "Format detection for syslog, Apache/Nginx and JSON; one event schema; rejected-line "
        "reporting (`parsers.py`). Built on an earlier browser prototype that parsed the same formats.",
        "8 parser unit tests; runs on public sample logs"],
       ["2. Core back end", "Database model, sign-in and roles, five detection rules, MITRE mapping, alerts with evidence, "
        "triage state machine, REST API, attack simulator",
        "22 detection and triage unit tests, 31 severity-function tests, 13 API integration tests"],
       ["3. Console and deployment", "React console with nine screens, Docker files, start script, documentation",
        "System testing in the browser, performance measurement"]],
      [1.6, 3.2, 1.5])
para("The model also absorbed change. Defects found while testing one increment were fixed before the next, and the "
     "regression tests were rerun after each fix:")
table("Defects found and fixed during development",
      ["Found in", "How it was found", "Defect", "Fix"],
      [["Increment 1", "Unit test failed", "ISO-8601 syslog times with an offset (+02:00) were stored without converting to UTC",
        "Convert every parsed time to UTC"],
       ["Increment 1", "Parsing real web logs", "Access-log lines whose referrer contains escaped quotes (\\\") were rejected",
        "Quoted fields accept escaped characters"],
       ["Increment 1", "Parsing real auth logs", "A UTF-8 byte-order mark made the first line of a file unreadable",
        "Strip the byte-order mark before parsing"],
       ["Increment 3", "System testing in the browser", "Alert times were shown in local time (IST) while the raw lines are UTC",
        "Show all times in UTC, labelled"],
       ["Increment 3", "System testing in the browser", "Long IP addresses overlapped their counts on the dashboard",
        "Wrapping layout for the IP list"],
       ["Increment 3", "`npm audit` dependency check", "Older Vite and React Router versions had published vulnerabilities",
        "Upgraded to current versions (0 vulnerabilities)"]],
      [1.0, 1.4, 2.3, 1.6], size=9.5)
para("Three design decisions also changed between Lab Evaluation 1 and the build, and the design documents in this "
     "report show the system as built: primary keys are integers instead of UUIDs; the User entity has no e-mail field "
     "because nothing used it; and rule evaluation lives in the `detection` module instead of a `DetectionRule.evaluate()` "
     "method, so that the rules can be unit-tested without a database.")

# ================================================================== Chapter 4
chapter("Chapter 4: Requirements Engineering")
h2("4.1 Requirement Elicitation")
para("Requirements were collected with the following techniques:")
bullets([
    ("Existing-system analysis: ", "the team studied how logs are searched manually (grep, less) and what commercial SIEMs "
                                   "(Splunk, IBM QRadar, Wazuh) offer, to separate essential from optional features."),
    ("Document and domain analysis: ", "the formats of Linux auth.log/syslog and Apache/Nginx access logs, and the MITRE "
                                       "ATT&CK techniques for credential access, scanning and privilege escalation."),
    ("User discussions: ", "team discussions around two personas, an analyst who triages alerts and an administrator who "
                           "manages access and tuning, answering the inception questions: who asks for the system, who uses "
                           "it, what is the benefit, and what is a good output."),
    ("Prototyping: ", "a browser-based parser prototype was used to confirm which fields can be extracted from each format."),
])
para("Formal interviews and questionnaires with external users were not carried out; this is a limitation (Chapter 10).")
h2("4.2 Functional Requirements")
table("Functional requirements",
      ["ID", "Requirement", "Status"],
      [["FR-1", "The system shall let registered users sign in with a username and password, issue a JWT token, and "
                "separate Administrator and Analyst roles.", "Implemented"],
       ["FR-2", "The system shall accept uploads of Linux auth.log/syslog, Apache/Nginx access logs and JSON-lines logs up to 10 MB.", "Implemented"],
       ["FR-3", "The system shall recognise the log format automatically using regular-expression heuristics.", "Implemented"],
       ["FR-4", "The system shall normalize every valid line into one schema (time, host, process, event type, outcome, "
                "source IP, username, HTTP fields, raw line) and report malformed lines.", "Implemented"],
       ["FR-5", "The system shall run five sliding-window rules: brute force, password spraying, 401/403/404 scan, "
                "suspicious sudo, and login success after failures.", "Implemented"],
       ["FR-6", "The system shall generate explainable alerts with the raw evidence lines and a recommended response.", "Implemented"],
       ["FR-7", "The system shall map every rule to a MITRE ATT&CK technique.", "Implemented"],
       ["FR-8", "The system shall support the triage workflow NEW to INVESTIGATING to RESOLVED, or to FALSE_POSITIVE, with notes.", "Implemented"],
       ["FR-9", "Administrators shall be able to create, enable and disable users, and change rule thresholds and windows.", "Implemented"],
       ["FR-10", "The system shall provide a dashboard, event search and an attack simulator for testing.", "Implemented"]],
      [0.6, 4.7, 1.0], size=10)
h2("4.3 Non-Functional Requirements")
b10 = BENCH["ingest_10k_auth"]
api_max = max(v["median"] for v in BENCH["api_ms"].values())
table("Non-functional requirements and measured results",
      ["Category", "Requirement", "Result"],
      [["Performance", "Dashboard and list API responses under 500 ms", f"Medians {min(v['median'] for v in BENCH['api_ms'].values()):.0f}–{api_max:.0f} ms (Section 9.4)"],
       ["Performance", "Analyse 10,000 log lines in under 5 s", f"{b10['median_wall_s']:.2f} s"],
       ["Security", "Passwords stored as salted bcrypt hashes, work factor 12", "Implemented"],
       ["Security", "Stateless HS256 JWT tokens that expire after 30 minutes", "Implemented and tested"],
       ["Security", "Role checks on every admin endpoint", "Implemented and tested (HTTP 403)"],
       ["Reliability", "Malformed lines must not stop processing", "Implemented and tested"],
       ["Reliability", "Upload size limit of 10 MB", "Implemented and tested (HTTP 413)"],
       ["Reliability", "Each upload is stored in one database transaction", "Implemented (single commit)"],
       ["Usability", "Responsive web console with clear severity and status indicators", "Implemented (Section 6.6)"],
       ["Availability", "Runs without internet access after installation", "Implemented"],
       ["Maintainability", "Modular code, automated tests, documented setup", f"{LINKS['tests_total']} tests, README"],
       ["Portability", "Runs on Windows, Linux and macOS; Docker deployment",
        "Runs on Windows; Docker files written" + ("; verified" if LINKS["docker_verified"] else ", not yet run on our machine")],
       ["Resource use", "Under 500 MB of memory", f"At most {BENCH['ingest_real_web']['peak_rss_mb']:.0f} MB measured"]],
      [1.2, 3.1, 2.0], size=10)
h2("4.4 User Requirements")
bullets([
    "UR-1: As an analyst, I want to upload a log file and see within seconds whether it contains attacks.",
    "UR-2: As an analyst, I want every alert to show the original log lines, so that I can verify it myself.",
    "UR-3: As an analyst, I want to know which attack technique an alert represents and what to do next.",
    "UR-4: As an analyst, I want to record that I am investigating an alert and close it as resolved or false positive.",
    "UR-5: As an analyst, I want to search all events by IP address, username or text.",
    "UR-6: As an administrator, I want to create and disable accounts and decide who is an administrator.",
    "UR-7: As an administrator, I want to tune rule thresholds to reduce noise without changing code.",
    "UR-8: As a manager, I want a dashboard that shows open alerts by severity and technique.",
])
h2("4.5 System Requirements")
bullets([
    "SR-1: The server exposes a REST API under `/api` that exchanges JSON and requires a Bearer token on every endpoint except sign-in and health.",
    "SR-2: The database stores users, log files, events, rules, MITRE techniques, alerts and alert-event links with foreign keys.",
    "SR-3: The parser identifies the format from the first 25 non-empty lines and processes each line independently.",
    "SR-4: Each rule groups candidate events by IP address or user, sorts them by time and slides a window over them in linear time.",
    "SR-5: Status changes are validated against the triage state machine; invalid changes return HTTP 409.",
    "SR-6: Uploads larger than 10 MB return HTTP 413; empty or unrecognised files return HTTP 422.",
    "SR-7: The React console stores the token in session storage and signs out automatically when it expires.",
])
h2("4.6 Hardware Requirements")
table("Hardware requirements",
      ["Component", "Minimum", "Used for development"],
      [["Server CPU", "2 cores, 64-bit", "AMD Ryzen 7 5800H, 8 cores"],
       ["Server memory", "2 GB (application under 200 MB plus PostgreSQL)", "32 GB"],
       ["Server storage", "1 GB plus space for uploaded logs", "SSD"],
       ["Client", "Any computer with a modern web browser", "Windows 11 laptop, Microsoft Edge"],
       ["Network", "Local network or HTTP access to port 8000", "localhost"]],
      [1.4, 2.6, 2.3])
h2("4.7 Software Requirements")
table("Software requirements",
      ["Software", "Version used", "Purpose"],
      [["Operating system", "Windows 11 (Linux or macOS also supported)", "Development and deployment"],
       ["Python", "3.13", "Back-end language"],
       ["FastAPI, uvicorn", "0.165, 0.55", "REST API framework and ASGI server"],
       ["SQLAlchemy, psycopg", "2.1, 3.3", "ORM and PostgreSQL driver"],
       ["PostgreSQL", "18.7", "Relational database (SQLite supported for quick local runs)"],
       ["bcrypt, PyJWT, pydantic", "5.0, 2.15, 2.14", "Password hashing, tokens, validation"],
       ["Node.js, npm", "24 LTS, 11", "Build tooling for the front end"],
       ["React, React Router, Vite, Tailwind CSS", "18.3, 7.18, 8.4, 3.4", "Web console"],
       ["pytest, httpx, radon", "9.2, 0.29, 6.0", "Testing and code metrics"],
       ["Docker, Docker Compose", "Docker Desktop", "Containerised deployment"],
       ["Git, GitHub", "2.x", "Version control and code hosting"]],
      [2.1, 1.7, 2.5])

# ================================================================== Chapter 5
chapter("Chapter 5: System Analysis")
h2("5.1 Existing System")
para("In the teams this project targets, logs are handled manually. An administrator copies log files from each server "
     "and searches them with command-line tools, for example `grep \"Failed password\" auth.log`, or opens them in a text "
     "editor. Each format needs different searches. Findings are written in chat messages or spreadsheets. Larger "
     "organisations buy a SIEM (Splunk, IBM QRadar) or run an open-source stack such as Wazuh or the Elastic Stack, which "
     "need agents, servers and specialist configuration.")
h2("5.2 Limitations of the Existing System")
bullets([
    "Searching line by line is slow, and patterns over time (bursts of failures, many usernames from one address) are hard to see.",
    "Each log format needs its own commands; there is no common view of events.",
    "Nothing records which events were already checked or what was decided.",
    "Results depend on the individual's experience; there is no consistent mapping to attack techniques.",
    "Commercial SIEMs carry licence costs; open-source SIEM stacks need significant setup and hardware.",
])
h2("5.3 Proposed System and its Advantages")
para("The Security Log Analyzer accepts the same log files through a web console, normalizes them into one schema, runs "
     "the detection rules automatically and keeps alerts and decisions in a database.")
bullets([
    "Automatic detection of the five most common patterns, including those that only appear over time.",
    "One searchable event schema across all formats.",
    "Explainable alerts: evidence lines, MITRE ATT&CK technique and recommended response.",
    "Recorded triage workflow with notes and timestamps.",
    "Role-based access, no licence cost and modest hardware needs.",
])
h2("5.4 Use-Case Model")
para("**Actors.** The Security Analyst uploads logs, reviews alerts, searches events and runs the simulator. The "
     "Administrator can do everything an analyst can (generalization) and also manages users, tunes rules and deletes "
     "log files. **Use cases** UC-1 to UC-13 are shown in Figure " + str(next_figure()) + ". Uploading a file always "
     "includes normalization, which includes rule evaluation, which includes MITRE mapping; format detection extends "
     "the upload when the user leaves the format on automatic.")
figure(FIG / "usecase.png", "UML use-case diagram", width=5.6)
h2("5.5 Use-Case Descriptions")


def use_case(title, rows):
    table(title, ["Field", "Description"], rows, [1.4, 4.9], size=10)


use_case("Use case UC-1: Sign in", [
    ["Actor", "Security Analyst or Administrator"],
    ["Preconditions", "The user has an active account."],
    ["Main flow", "1. The user opens the console. 2. Enters username and password. 3. The system verifies the bcrypt hash. "
                  "4. The system issues a JWT valid for 30 minutes. 5. The console shows the dashboard and the menu for the role."],
    ["Alternative flow", "3a. Wrong password, unknown or disabled user: the system returns HTTP 401 and shows "
                         "\"Incorrect username or password\". 5a. When the token expires, the console signs the user out."],
    ["Postcondition", "The user holds a valid token for later requests."]])
use_case("Use case UC-2: Upload log file", [
    ["Actor", "Security Analyst or Administrator"],
    ["Preconditions", "The user is signed in."],
    ["Main flow", "1. The user selects a file, optionally a format and a year. 2. The system checks the size (≤ 10 MB). "
                  "3. The system detects the format (UC-3). 4. Each line is normalized (UC-4). 5. The rules run (UC-5) and "
                  "alerts are mapped to MITRE (UC-6). 6. The system shows lines, normalized and rejected counts, alerts "
                  "and processing time, with links to the alerts and events."],
    ["Alternative flow", "2a. File over 10 MB: HTTP 413, upload refused. 2b. Empty file: HTTP 422. 3a. Format not "
                         "recognised: HTTP 422 with the supported formats. 4a. Malformed line: recorded as rejected with "
                         "its line number and reason; processing continues."],
    ["Postcondition", "The file, its events and any alerts are stored in one transaction."]])
use_case("Use case UC-9: Investigate and triage alert", [
    ["Actor", "Security Analyst or Administrator"],
    ["Preconditions", "The user is signed in and at least one alert exists."],
    ["Main flow", "1. The user opens an alert. 2. The system shows severity, status, source IP, account, times, rule "
                  "settings, MITRE technique, recommended response and the evidence lines. 3. The user starts the "
                  "investigation; the status becomes INVESTIGATING and the change is logged with user and time. 4. The "
                  "user adds a note. 5. The user marks the alert RESOLVED."],
    ["Alternative flow", "3a. The user marks a NEW alert FALSE_POSITIVE directly. 5a. The user marks it FALSE_POSITIVE "
                         "instead. 5b. A change not allowed by the state machine (for example NEW to RESOLVED) is refused "
                         "with HTTP 409 and the console shows the reason."],
    ["Postcondition", "The alert's status and notes are stored; closed alerts offer no further transitions."]])
use_case("Use case UC-11: Tune detection rules", [
    ["Actor", "Administrator"],
    ["Preconditions", "The user is signed in with the Administrator role."],
    ["Main flow", "1. The administrator opens Detection rules. 2. Changes a threshold (1–1,000) or window (1–86,400 s), "
                  "or disables a rule. 3. The system validates and saves the change. 4. The new settings apply to the "
                  "next upload."],
    ["Alternative flow", "2a. Value out of range: HTTP 422 with the message. 1a. An analyst sees the rules read-only; a "
                         "direct API call returns HTTP 403."],
    ["Postcondition", "Rule settings are updated."]])
use_case("Use case UC-12: Manage user accounts", [
    ["Actor", "Administrator"],
    ["Preconditions", "The user is signed in with the Administrator role."],
    ["Main flow", "1. The administrator opens Users. 2. Enters a username (3–64 letters, digits, _ . -), a password "
                  "(8–72 characters) and a role. 3. The system hashes the password and creates the account. "
                  "4. The administrator can disable or re-enable other accounts."],
    ["Alternative flow", "3a. Username already exists: HTTP 409. 3b. Invalid username or short password: HTTP 422. "
                         "4a. Administrators cannot disable or demote themselves (HTTP 400)."],
    ["Postcondition", "The account list reflects the change; disabled users can no longer sign in."]])

# ================================================================== Chapter 6
chapter("Chapter 6: System Design")
h2("6.1 System Architecture")
n = next_figure()
para(f"Figure {n} shows the architecture: User → Presentation (React console) → Application layer (FastAPI) → Database "
     "(PostgreSQL). The browser talks to the server only through the REST API.")
figure(FIG / "architecture.png", "Three-tier system architecture", width=6.2)
h2("6.2 Architectural Design")
para("The system uses a **three-tier, client-server architecture**, and the application tier is itself **layered**:")
bullets([
    ("Presentation tier: ", "a React single-page application. It holds no business rules; it renders data and sends "
                            "user actions to the API."),
    ("Application tier: ", "FastAPI with three layers. The API layer (`routers.py`, `schemas.py`, `security.py`) handles "
                           "HTTP, validation and authorisation. The business-logic layer (`services.py`, `parsers.py`, "
                           "`detection.py`, `triage.py`, `simulator.py`) contains the use cases and rules as plain Python, "
                           "testable without a server. The data-access layer (`models.py`, `database.py`) maps classes to tables."),
    ("Data tier: ", "PostgreSQL stores all persistent data with foreign keys and transactions."),
])
para("This separation lets the rules be tested in isolation, allows the database to be swapped (SQLite for quick local "
     "runs), and keeps the console replaceable. Figure " + str(next_figure()) + " shows the components and their dependencies.")
figure(FIG / "component.png", "UML component diagram", width=6.3)
h2("6.3 UML Diagrams")
h3("Class diagrams")
n = next_figure()
para(f"Figure {n} shows the domain classes, which are also the database entities, with their multiplicities. Figure "
     f"{n + 1} shows the business-logic modules and the data classes they exchange.")
figure(FIG / "class.png", "UML class diagram of the domain model", width=6.3)
figure(FIG / "modules.png", "UML class diagram of the business-logic modules", width=6.3)
h3("Sequence diagram")
n = next_figure()
para(f"Figure {n} shows the main use case, uploading a log file, from the click in the browser to the stored alerts, "
     "including the error paths for invalid tokens, oversized files and unknown formats.")
figure(FIG / "sequence.png", "UML sequence diagram for uploading and analysing a log file", width=6.3)
h3("Activity diagram")
n = next_figure()
para(f"Figure {n} shows the workflow in two lanes: upload and detection, then alert triage.")
figure(FIG / "activity.png", "UML activity diagram", height=8.0)
h3("State diagram")
n = next_figure()
para(f"An alert's life cycle is a state machine (Figure {n}), implemented in `triage.py` as a transition table.")
figure(FIG / "state.png", "UML state diagram of an alert", width=3.9)
h3("Deployment diagram")
n = next_figure()
para(f"Figure {n} shows the deployment with Docker Compose: one container for the application, which also serves the "
     "built console, and one for PostgreSQL with a persistent volume.")
figure(FIG / "deployment.png", "UML deployment diagram", width=6.2)
h2("6.4 Database Design")
n = next_figure()
para(f"Figure {n} shows the entity-relationship diagram. All tables are in third normal form; the many-to-many "
     "relationship between alerts and the events that prove them is resolved by the junction table `alert_events`.")
figure(FIG / "er.png", "Entity-relationship diagram", height=7.2)
table("Database tables, keys and relationships",
      ["Table", "Primary key", "Foreign keys", "Relationship"],
      [["users", "id", "—", "One user uploads many log files"],
       ["log_files", "id", "uploaded_by_id → users.id", "One file contains many events; produces many alerts"],
       ["events", "id", "log_file_id → log_files.id (ON DELETE CASCADE)", "Many events per file"],
       ["mitre_techniques", "id (e.g. T1110.001)", "—", "One technique classifies one or more rules"],
       ["detection_rules", "id (code is unique)", "technique_id → mitre_techniques.id", "One rule raises many alerts"],
       ["alerts", "id", "rule_id → detection_rules.id; log_file_id → log_files.id (SET NULL)", "Many alerts per rule and per file"],
       ["alert_events", "(alert_id, event_id)", "alert_id → alerts.id, event_id → events.id (both CASCADE)",
        "Many-to-many link between alerts and evidence events"]],
      [1.25, 1.2, 2.3, 1.55], size=9.5)
table("Columns of the events table",
      ["Column", "Type", "Description"],
      [["id", "integer, PK", "Event identifier"], ["log_file_id", "integer, FK", "File the line came from"],
       ["line_number", "integer", "Line number in the original file"], ["timestamp", "timestamp with time zone", "Event time in UTC"],
       ["source_format", "varchar(32)", "syslog, apache or json"], ["host, process", "varchar", "Host name and program (sshd, sudo, httpd)"],
       ["event_type", "varchar(48)", "auth_failure, auth_success, invalid_user, sudo_command, sudo_failure, session_open, "
                                     "session_close, http_request, service_message"],
       ["outcome", "varchar(16)", "success, failure or unknown"], ["source_ip, username", "varchar", "Who and from where, when present"],
       ["http_method, http_path, http_status", "varchar, text, integer", "HTTP request fields for web logs"],
       ["message, raw", "text", "Message part and the full original line (evidence)"]],
      [1.9, 1.6, 2.8], size=9.5)
h2("6.5 Data Flow Diagrams")
n = next_figure()
para(f"The context diagram (Figure {n}) treats the system as one process. Level 1 (Figure {n + 1}) splits it into six "
     f"processes and six data stores, and Level 2 (Figure {n + 2}) refines process 3.0, detection.")
figure(FIG / "dfd0.png", "Context-level DFD (Level 0)", width=6.0)
figure(FIG / "dfd1.png", "Level-1 DFD", width=6.3)
figure(FIG / "dfd2.png", "Level-2 DFD of process 3.0 (Detect)", height=6.0)
h2("6.6 Interface Design")
para("The console uses a fixed navigation sidebar, a page title with a one-line explanation, and cards and tables for "
     "content. Severity uses consistent colours (critical red, high orange, medium amber) and status uses badges. "
     "The screens below were captured from the running application with demonstration data.")
for name, text in (("login", "Sign-in screen"), ("dashboard", "Dashboard"), ("upload", "Upload screen after running the attack simulator"),
                   ("alerts", "Alert list with severity, technique and status"), ("alert_detail", "Alert detail with evidence, MITRE technique and triage"),
                   ("events", "Event search across normalized events"), ("rules", "Detection rule settings (administrator view)"),
                   ("users", "User management (administrator only)")):
    figure(SHOT / f"{name}.png", text, width=6.0)

# ================================================================== Chapter 7
chapter("Chapter 7: Project Planning and Management")
h2("7.1 Project Schedule")
h3("a. Cost estimation with COCOMO")
para("Effort and development time were estimated with the Constructive Cost Model (COCOMO 81, Boehm). Size is measured "
     "in delivered source lines of code (SLOC), counted without blank lines, comments, docstrings and test code. Python "
     "lines were counted with the `radon` tool and JavaScript/CSS lines with a script in the repository "
     "(`docs/build/planning.py`).")
table("Size of the delivered code",
      ["Part", "Files", "SLOC"],
      [["Back end (Python: models, parsers, detection, API, security)", "14", f"{SIZE['backend_sloc']:,}"],
       ["Front end (React pages, components, CSS)", "15", f"{SIZE['frontend_sloc']:,}"],
       ["Configuration and deployment (Dockerfile, compose, build config)", "6", f"{SIZE['config_sloc']:,}"],
       ["**Total delivered**", "35", f"**{SIZE['delivered_sloc']:,}** (KLOC = {SIZE['kloc']:.2f})"],
       ["Test code (not counted)", "5", f"{SIZE['test_sloc']:,}"]],
      [3.9, 0.8, 1.6], center_cols=(1, 2))
para("The project is in **organic mode**: a small team, a familiar environment, flexible requirements and well under "
     "50 KLOC. The Basic COCOMO equations and coefficients are:")
table("Basic COCOMO coefficients",
      ["Mode", "a", "b", "c", "d"],
      [["**Organic (used)**", "2.4", "1.05", "2.5", "0.38"], ["Semi-detached", "3.0", "1.12", "2.5", "0.35"],
       ["Embedded", "3.6", "1.20", "2.5", "0.32"]], [2.0, 0.9, 0.9, 0.9, 0.9], center_cols=(1, 2, 3, 4))
code_block([
    "Effort       E = a × (KLOC)^b",
    f"               = 2.4 × ({SIZE['kloc']:.2f})^1.05 = {CB['effort_pm']:.2f} person-months",
    "Time         D = c × (E)^d",
    f"               = 2.5 × ({CB['effort_pm']:.2f})^0.38 = {CB['tdev_months']:.2f} months",
    "Staff        P = E / D",
    f"               = {CB['effort_pm']:.2f} / {CB['tdev_months']:.2f} = {CB['staff']:.2f} persons",
    "Productivity = SLOC / E",
    f"               = {SIZE['delivered_sloc']:,} / {CB['effort_pm']:.2f} = {CB['productivity']:.0f} SLOC per person-month",
])
para(f"With the team's three members the effort corresponds to {CB['effort_pm']:.2f} / 3 ≈ {CB['effort_pm'] / 3:.1f} "
     f"months, about {CPM['project_days']} working days, which matches the CPM schedule below. COCOMO's nominal "
     f"{CB['tdev_months']:.2f}-month schedule assumes about {CB['staff']:.1f} people; a larger team shortens the calendar "
     "time but not in direct proportion, because work has to be divided and coordinated.")
para("For comparison, **Intermediate COCOMO** (organic: E = 3.2 × KLOC^1.05 × EAF) adjusts the estimate with cost "
     "drivers. The ratings below use Boehm's multipliers; all other drivers are nominal (1.00).")
table("Intermediate COCOMO cost drivers",
      ["Driver", "Rating", "Multiplier", "Reason"],
      [[f"{d['code']} ({d['name']})", d["rating"], f"{d['multiplier']:.2f}", d["reason"]] for d in CI["drivers"]]
      + [["**EAF (product)**", "", f"**{CI['eaf']:.3f}**", ""]],
      [2.2, 0.8, 0.9, 2.4], size=10, center_cols=(1, 2))
para(f"This gives E = 3.2 × {SIZE['kloc']:.2f}^1.05 × {CI['eaf']:.3f} = {CI['effort_pm']:.2f} person-months and "
     f"D = 2.5 × {CI['effort_pm']:.2f}^0.38 = {CI['tdev_months']:.2f} months. The higher figure reflects the reliability "
     "and complexity demands of a security tool and the team's first experience in this domain, and is treated as a "
     "cautious upper bound; Basic COCOMO is used for the schedule.")
h3("b. Project planning with AoN/AoA networks and CPM")
para("The work after requirements was divided into activities that follow the subcomponents of the class diagram "
     "(for example D builds the parser for LogFile and Event, G the Alert and AlertEvent classes). Durations are in "
     "working days. The forward pass computes the earliest start and finish (ES = max EF of predecessors, EF = ES + "
     "duration); the backward pass computes the latest finish and start (LF = min LS of successors, LS = LF − duration); "
     "slack = LS − ES. Activities with zero slack form the critical path.")
rows = [[a["id"], a["name"], a["days"], ", ".join(a["pred"]) or "—", a["es"], a["ef"], a["ls"], a["lf"], a["slack"],
         "Yes" if a["critical"] else ""] for a in CPM["activities"]]
table("Activities and CPM results",
      ["ID", "Activity (class-diagram subcomponent)", "Days", "After", "ES", "EF", "LS", "LF", "Slack", "Critical"],
      rows, [0.35, 2.3, 0.45, 0.5, 0.4, 0.4, 0.4, 0.4, 0.45, 0.7], size=9, center_cols=(0, 2, 3, 4, 5, 6, 7, 8, 9))
table("All paths through the network",
      ["Path", "Length (days)"],
      [[p["path"], p["days"]] for p in CPM["paths"]], [3.5, 1.4], center_cols=(1,))
para(f"The critical path is **{' → '.join(CPM['critical_path'])}**, {CPM['project_days']} working days. Authentication "
     "(C) has 13 days of slack, the MITRE catalogue (E) 4 days and testing (J) 3 days, so a delay in those activities up "
     "to their slack does not move the end date, while any delay on the critical path does. The networks follow.")

landscape = orientation(True)
figure(FIG / "aon.png", "Activity-on-node (AoN) network with ES, duration, EF / LS, slack, LF; critical path in red", width=9.2)
figure(FIG / "aoa.png", "Activity-on-arrow (AoA) network; dashed arrows are dummy activities", width=9.2)
h2("7.2 Gantt Chart")
figure(FIG / "gantt.png", "Gantt chart of the CPM schedule (working days); hatched bars show slack", width=9.2)
orientation(False)

# ================================================================== Chapter 8
chapter("Chapter 8: Implementation")
h2("8.1 Technology Stack")
table("Technology stack",
      ["Layer", "Technology"],
      [["Programming languages", "Python 3.13 (back end), JavaScript with JSX (front end), SQL"],
       ["Frameworks", "FastAPI with uvicorn (REST API); React 18 with React Router and Vite (console)"],
       ["Database", "PostgreSQL 18 through SQLAlchemy 2 ORM and psycopg 3; SQLite for quick local runs"],
       ["APIs", f"Own REST API (about 20 endpoints, OpenAPI documentation at /docs); MITRE ATT&CK technique references"],
       ["Libraries", "pydantic (validation), bcrypt (password hashing), PyJWT (tokens), python-multipart (uploads), Tailwind CSS (styling)"],
       ["Testing and tools", "pytest, httpx test client, radon (metrics), Git and GitHub, Docker"]],
      [1.6, 4.7])
para(f"Source code: {LINKS['github']}. Demonstration video: {LINKS['video']}.")
h2("8.2 Module-wise Implementation")
table("Modules of the back end and front end",
      ["Module", "Responsibility"],
      [["`config.py`, `database.py`", "Settings from environment variables or .env; SQLAlchemy engine and sessions"],
       ["`models.py`", "Seven ORM classes (User, LogFile, Event, MitreTechnique, DetectionRule, Alert, AlertEvent), indexes, cascades"],
       ["`parsers.py`", "Format detection, syslog/Apache/JSON parsers, auth-message classification into event types"],
       ["`detection.py`", "Sliding-window helper, the five rules, severity function, `run_rules`"],
       ["`triage.py`", "Alert state machine (transition table and check)"],
       ["`services.py`", "Upload use case: parse, store, detect, create alerts in one transaction"],
       ["`security.py`", "bcrypt hashing, JWT creation and checking, `get_current_user`, `require_admin`"],
       ["`schemas.py`", "pydantic request and response models with validation rules"],
       ["`routers.py`", "REST endpoints for auth, users, logs, events, alerts, rules, MITRE, dashboard, simulator"],
       ["`seed.py`, `simulator.py`", "Reference data (techniques, default rules, first admin); synthetic attack logs"],
       ["`frontend/src/pages/*`", "Nine screens: Login, Dashboard, Upload, Alerts, Alert detail, Events, Log files, Rules, Users"],
       ["`frontend/src/api.js`, `auth.jsx`", "API client with bearer token and error messages; session handling and auto sign-out"]],
      [2.1, 4.2], size=10)
h2("8.3 Important Algorithms")
h3("Format detection")
para("The first 25 non-empty lines are tested against the syslog (classic and ISO-8601), Apache/Nginx and JSON patterns; "
     "the format matching the most lines wins. If no line matches, the upload is refused with HTTP 422.")
h3("Sliding-window incident detection")
para("Each rule selects its candidate events (for example failed logins), groups them by a key (source IP, or IP and "
     "username), sorts each group by time and slides a window over it with two pointers. When the window reaches the "
     "threshold, the window's events start or extend an incident; overlapping qualifying windows are merged, so one "
     "attack burst produces one alert. Each event enters and leaves the window once, so a group of n events is processed "
     "in O(n) after sorting (O(n log n) overall).")
code_block([
    "for end, event in enumerate(events):            # sorted by time",
    "    while event.time - events[start].time > window: start += 1",
    "    measure = end - start + 1        # spraying: distinct usernames",
    "    if measure >= threshold:",
    "        if incident and start <= incident.last: incident.extend(end)",
    "        else: close(incident); incident = new(start, end)",
])
para("Password spraying uses the same helper but measures the number of **distinct usernames** in the window. The "
     "success-after-failures rule keeps the failures of each IP within the window and raises a critical alert when a "
     "successful login follows at least three of them.")
h3("Severity assignment")
para("`brute_force_severity(failures, threshold)` returns no alert below the threshold, MEDIUM from the threshold, HIGH "
     "from twice and CRITICAL from four times the threshold. It is the function tested in Section 9.3.")
table("Detection rules and their MITRE ATT&CK mapping",
      ["Rule", "Fires when (default)", "Severity", "MITRE technique"],
      [["SSH brute force", "≥ 5 failed logins for one user from one IP within 300 s", "MEDIUM / HIGH / CRITICAL", "T1110.001 Password Guessing"],
       ["Password spraying", "One IP fails as ≥ 5 different users within 600 s", "HIGH", "T1110.003 Password Spraying"],
       ["Web 401/403/404 scan", "≥ 10 responses 401, 403 or 404 for one IP within 60 s", "MEDIUM", "T1595.003 Wordlist Scanning"],
       ["Suspicious sudo", "Failed sudo password, or sudo running downloads, shells, or edits of /etc/shadow or /etc/sudoers", "HIGH", "T1548.003 Sudo and Sudo Caching"],
       ["Success after failures", "A login succeeds from an IP after ≥ 3 failures within 600 s", "CRITICAL", "T1078 Valid Accounts"]],
      [1.35, 2.55, 1.1, 1.3], size=9.5)
h2("8.4 Database Implementation")
para("Tables are created from the SQLAlchemy models at start-up, and reference data (five MITRE techniques, five rules) "
     "is seeded if missing. Indexes on `events.timestamp`, `events.source_ip`, `events.log_file_id` and `alerts.status` "
     "support the time-window queries and filters; `users.username` and `detection_rules.code` are unique. Events are "
     "inserted in one batch per file, and the whole upload (file, events, alerts, links) is committed in a single "
     "transaction, so a failure leaves no partial data. Deleting a file removes its events and alerts through cascades.")
h2("8.5 Input Validation")
table("Input validation rules",
      ["Input", "Rule", "Response when invalid"],
      [["Username (new user)", "3–64 characters: letters, digits, _ . -", "HTTP 422"],
       ["Password (new user)", "8–72 characters (bcrypt limit of 72 bytes)", "HTTP 422"],
       ["Role", "ADMIN or ANALYST", "HTTP 422"],
       ["Upload file", "Not empty; at most 10 MB; recognised format", "HTTP 422 / 413 / 422"],
       ["Upload year, log format", "Year 1970–2100; format syslog, apache or json", "HTTP 422"],
       ["Rule threshold, window", "Threshold 1–1,000; window 1–86,400 seconds", "HTTP 422"],
       ["Alert status, notes", "One of the four statuses; notes up to 2,000 characters", "HTTP 422"],
       ["List paging and search", "limit 1–500, offset ≥ 0, search text up to 200 characters", "HTTP 422"],
       ["Each log line", "Must match the detected format and contain a valid timestamp", "Recorded as rejected; processing continues"]],
      [1.6, 3.0, 1.7], size=10)
para("Validation is declared once in pydantic schemas and FastAPI parameters, so every endpoint checks its input before "
     "any business logic runs. The console repeats the main checks (file size, password length) for faster feedback.")
h2("8.6 Exception and Error Handling")
table("Error handling",
      ["Situation", "Handling"],
      [["Malformed log line", "`ParseError` caught per line; line number, reason and text returned in the rejected list"],
       ["Unknown format / empty file", "HTTP 422 with a message listing supported formats; database transaction rolled back"],
       ["File too large", "Read at most 10 MB + 1 byte; HTTP 413 without reading the rest"],
       ["Missing, invalid or expired token", "HTTP 401 with WWW-Authenticate header; console signs the user out"],
       ["Analyst calls an admin endpoint", "HTTP 403 \"Admin role required\""],
       ["Invalid triage transition", "`InvalidTransition` mapped to HTTP 409 with the reason"],
       ["Duplicate username", "HTTP 409"],
       ["Unknown record id", "HTTP 404"],
       ["Front-end request failure", "Message from the API shown in a red banner; no crash of the page"]],
      [2.1, 4.2], size=10)
h2("8.7 Security Implementation")
bullets([
    ("Authentication: ", "username and password checked against a bcrypt hash; a signed HS256 JWT with subject, role, "
                         "issue time and 30-minute expiry is returned."),
    ("Authorization: ", "every endpoint except sign-in and health depends on `get_current_user`; administrator "
                        "endpoints also depend on `require_admin`. Disabled users are refused even with a valid token."),
    ("Password protection: ", "bcrypt with a random salt and work factor 12 (about 0.2 s per check, which slows "
                              "guessing); passwords are never stored or logged in clear text."),
    ("Input sanitization: ", "all database access uses SQLAlchemy parameterised queries, which prevents SQL injection; "
                             "React escapes all displayed text, including raw log lines, which prevents cross-site scripting; "
                             "uploads are size-limited and parsed as text only."),
    ("Session management: ", "the token is kept in the browser's session storage, removed on sign-out or when the tab "
                             "closes, and the console signs out automatically at expiry."),
    ("Configuration: ", "secrets (JWT key, database password, first admin password) come from a `.env` file that is "
                        "excluded from Git; CORS is limited to the console's origin; the Docker image runs as a non-root user."),
])

# ================================================================== Chapter 9
chapter("Chapter 9: Software Testing")
h2("9.1 Test Plan")
table("Test plan",
      ["Item", "Plan"],
      [["Items under test", "Parsers, detection rules, severity function, triage state machine, REST API, React console"],
       ["Levels", "Unit, integration, system, acceptance, alpha (beta planned)"],
       ["Techniques", "White box (control flow graph, cyclomatic complexity, basis paths); black box (equivalence partitioning, boundary value analysis)"],
       ["Environment", "Windows 11, Python 3.13, PostgreSQL 18.7 test database (SQLite also supported), Microsoft Edge"],
       ["Tools", "pytest, FastAPI TestClient (httpx), radon, browser developer tools"],
       ["Entry criteria", "Code of the increment compiles; previous tests pass"],
       ["Exit criteria", "All automated tests pass; every functional requirement has a passing acceptance test; no open critical defect"],
       ["Responsibilities", "Each member tests the module they built; a second member reviews"]],
      [1.5, 4.8], size=10)
h2("9.2 Testing Objectives and Levels")
h3("a. Unit testing")
para("Unit tests check single functions with no server: parsers, each detection rule (positive and negative cases), the "
     "sliding window, the triage state machine and the severity function.")
table("Automated test suite",
      ["Test file", "Level", "Tests", "What it checks"],
      [["test_parsers.py", "Unit", "8", "Format detection, syslog/ISO/Apache/JSON normalization, malformed lines, byte-order mark"],
       ["test_detection.py", "Unit", "22", "Sliding window, each of the five rules, disabled rules, simulator end to end, triage transitions"],
       ["test_brute_force_severity.py", "Unit (white and black box)", "31", "6 basis paths, 7 equivalence classes, 18 boundary values"],
       ["test_api.py", "Integration", "13", "Sign-in, tokens, roles, upload, limits, triage, rule tuning, dashboard through API and database"],
       ["**Total**", "", f"**{LINKS['tests_total']}**", f"All {LINKS['tests_total']} pass (pytest, PostgreSQL and SQLite)"]],
      [1.8, 1.2, 0.6, 2.7], size=9.5, center_cols=(2,))
h3("b. Integration testing")
para("Integration tests start the full FastAPI application against a separate PostgreSQL test database and call it "
     "through HTTP, so routing, validation, authentication, services and the database are exercised together.")
table("Integration test cases",
      ["ID", "Test", "Expected", "Result"],
      [["IT-1", "Sign in as admin, call /api/auth/me", "200, role ADMIN", "Pass"],
       ["IT-2", "Sign in with a wrong password", "401", "Pass"],
       ["IT-3", "Call /api/alerts without a token or with a bad token", "401", "Pass"],
       ["IT-4", "Call with an expired token", "401", "Pass"],
       ["IT-5", "Analyst calls /api/users and PATCH /api/rules", "403", "Pass"],
       ["IT-6", "Admin creates a user; duplicate; invalid input", "201; 409; 422", "Pass"],
       ["IT-7", "Upload 12 brute-force lines + 1 bad line", "syslog, 12 parsed, 1 rejected, 1 HIGH alert, T1110.001", "Pass"],
       ["IT-8", "Upload unknown text; upload empty file", "422; 422", "Pass"],
       ["IT-9", "Upload 10 MB + 1 byte", "413", "Pass"],
       ["IT-10", "Triage: NEW→RESOLVED, NEW→INVESTIGATING→RESOLVED", "409; 200, notes recorded", "Pass"],
       ["IT-11", "Raise brute-force threshold to 50, rerun simulator", "No brute-force alert; spraying still detected", "Pass"],
       ["IT-12", "Run both simulators, read dashboard", "2 files, 6 alerts, 6 open", "Pass"]],
      [0.55, 2.6, 2.4, 0.75], size=9.5, center_cols=(0, 3))
h3("c. System testing")
para("The complete application (React console, FastAPI, PostgreSQL) was tested in Microsoft Edge with simulated and real "
     "logs. Real logs came from the public CAM-LDS dataset (an SSH and APT scenario) and the Organization X web-server dataset.")
table("System test cases",
      ["ID", "Steps", "Expected", "Result"],
      [["ST-1", "Sign in with a wrong password, then the correct one", "Error message; then dashboard", "Pass"],
       ["ST-2", "Run the SSH attack simulator", "148 lines, 147 normalized, 1 rejected, 5 alerts", "Pass"],
       ["ST-3", "Run the web scan simulator", "1 scan alert (T1595.003)", "Pass"],
       ["ST-4", "Upload the real 14,413-line web log", "All lines normalized, 7 scan alerts, under 5 s", "Pass"],
       ["ST-5", "Upload the real CAM-LDS auth log (144 lines)", "Brute-force and success-after-failure alerts", "Pass"],
       ["ST-6", "Filter alerts by severity; open a critical alert", "Evidence lines, technique link, recommendation", "Pass"],
       ["ST-7", "Add a note, start investigating, resolve", "Status changes, notes logged with user and UTC time", "Pass"],
       ["ST-8", "Search events for \"Failed password\"", "Matching events; row expands to the raw line", "Pass"],
       ["ST-9", "Open rules and users pages as admin", "Editable rule settings; user list and form", "Pass"],
       ["ST-10", "Compare displayed times with raw lines", "Times match (UTC)", "Pass after fix"]],
      [0.55, 2.4, 2.6, 0.75], size=9.5, center_cols=(0, 3))
h3("d. Acceptance testing")
table("Acceptance tests against the functional requirements",
      ["Requirement", "Accepted by", "Result"],
      [["FR-1 Sign-in and roles", "IT-1 to IT-5, ST-1", "Accepted"],
       ["FR-2 Upload of three formats", "test_parsers.py, IT-7 to IT-9, ST-4, ST-5", "Accepted"],
       ["FR-3 Format detection", "test_detects_each_format, IT-8", "Accepted"],
       ["FR-4 Normalization, rejected lines", "test_parsers.py, IT-7, ST-2", "Accepted"],
       ["FR-5 Five sliding-window rules", "test_detection.py (rule tests), ST-2 to ST-5", "Accepted"],
       ["FR-6 Explainable alerts", "IT-7 (evidence events), ST-6", "Accepted"],
       ["FR-7 MITRE mapping", "IT-7 (T1110.001), ST-3, ST-6", "Accepted"],
       ["FR-8 Triage workflow", "Triage unit tests, IT-10, ST-7", "Accepted"],
       ["FR-9 Users and rule tuning", "IT-6, IT-11, ST-9", "Accepted"],
       ["FR-10 Dashboard, search, simulator", "IT-12, ST-2, ST-8", "Accepted"]],
      [2.0, 3.3, 1.0], size=10)
h3("e. Alpha testing")
para("Alpha testing was done in-house by the team on the development laptop with demonstration data, using the console "
     "as an analyst and as an administrator would. It found the two interface defects listed in the defects table of Section 3.4 "
     "(times shown in local time; overlapping IP addresses on the dashboard), both fixed and retested.")
h3("f. Beta testing")
para("Beta testing with users outside the team (for example classmates acting as analysts on their own lab servers' "
     "logs) has not been carried out yet. It is planned after this evaluation, with a short feedback form on clarity of "
     "alerts and ease of triage.")
h2("9.3 Testing Strategy")
h3("a. White-box testing: control flow graph and cyclomatic complexity")
para("The function `brute_force_severity` in `backend/app/detection.py` decides the severity of every brute-force alert. "
     "Its code, with the control-flow-graph node of each statement:")
code_block([
    "def brute_force_severity(failures: int, threshold: int = 5):",
    "    if threshold < 1:                                   # node 1",
    "        raise ValueError(\"threshold must be at least 1\")  # node 2",
    "    if failures < 0:                                    # node 3",
    "        raise ValueError(\"failures cannot be negative\")   # node 4",
    "    if failures < threshold:                            # node 5",
    "        return None                                     # node 6",
    "    if failures < 2 * threshold:                        # node 7",
    "        return MEDIUM                                   # node 8",
    "    if failures < 4 * threshold:                        # node 9",
    "        return HIGH                                     # node 10",
    "    return CRITICAL                                     # node 11",
    "                                                        # node 12 = exit",
])
n = next_figure()
figure(FIG / "cfg.png", "Control flow graph of brute_force_severity", width=3.9)
para(f"The graph in Figure {n} has N = 12 nodes, E = 16 edges and P = 5 decision nodes. The cyclomatic complexity is:")
code_block(["V(G) = E − N + 2 = 16 − 12 + 2 = 6",
            "V(G) = P + 1     = 5 + 1       = 6",
            "V(G) = number of regions      = 6"])
para("The radon tool independently reports a complexity of 6 for this function. Six independent paths therefore form the "
     "basis set, and one test case was written for each:")
table("Basis-path test cases",
      ["Path", "Nodes", "Input (failures, threshold)", "Expected", "Actual", "Result"],
      [["P1", "1-2-12", "(3, 0)", "ValueError", "ValueError", "Pass"],
       ["P2", "1-3-4-12", "(−1, 5)", "ValueError", "ValueError", "Pass"],
       ["P3", "1-3-5-6-12", "(3, 5)", "None", "None", "Pass"],
       ["P4", "1-3-5-7-8-12", "(7, 5)", "MEDIUM", "MEDIUM", "Pass"],
       ["P5", "1-3-5-7-9-10-12", "(15, 5)", "HIGH", "HIGH", "Pass"],
       ["P6", "1-3-5-7-9-11-12", "(25, 5)", "CRITICAL", "CRITICAL", "Pass"]],
      [0.5, 1.5, 1.5, 1.0, 1.0, 0.7], size=10, center_cols=(0, 2, 5))
h3("b. Black-box testing: equivalence partitioning and boundary value analysis")
para("The same function was then tested only from its specification: failures is a count (≥ 0), threshold is at least "
     "1 (default 5); below the threshold there is no alert, then MEDIUM, HIGH from twice and CRITICAL from four times the "
     "threshold.")
table("Equivalence classes (threshold = 5)",
      ["Class", "Input condition", "Valid?", "Test value", "Expected", "Result"],
      [["EC1", "failures < 0", "Invalid", "−5", "ValueError", "Pass"],
       ["EC2", "0 ≤ failures ≤ 4", "Valid", "2", "None", "Pass"],
       ["EC3", "5 ≤ failures ≤ 9", "Valid", "7", "MEDIUM", "Pass"],
       ["EC4", "10 ≤ failures ≤ 19", "Valid", "15", "HIGH", "Pass"],
       ["EC5", "failures ≥ 20", "Valid", "50", "CRITICAL", "Pass"],
       ["EC6", "threshold < 1", "Invalid", "threshold = −3", "ValueError", "Pass"],
       ["EC7", "failures not a number", "Invalid", "\"ten\"", "TypeError", "Pass"]],
      [0.55, 1.7, 0.75, 1.3, 1.1, 0.7], size=10, center_cols=(0, 2, 3, 5))
para("Boundary value analysis tests each edge from both sides (min − 1, min, min + 1, max − 1, max). The failures input "
     "has no upper limit, so the top class is tested only at its lower edge.")
table("Boundary value test cases (threshold = 5 unless stated)",
      ["Boundary", "Values", "Expected", "Result"],
      [["Lower limit of failures (0)", "−1 | 0, 1", "ValueError | None, None", "Pass"],
       ["Upper edge of no-alert class (4) / alert starts (5)", "3, 4 | 5, 6", "None, None | MEDIUM, MEDIUM", "Pass"],
       ["MEDIUM ends (9) / HIGH starts (10)", "8, 9 | 10, 11", "MEDIUM, MEDIUM | HIGH, HIGH", "Pass"],
       ["HIGH ends (19) / CRITICAL starts (20)", "18, 19 | 20, 21", "HIGH, HIGH | CRITICAL, CRITICAL", "Pass"],
       ["Lower limit of threshold (1)", "threshold 0 | 1, 2", "ValueError | MEDIUM, MEDIUM (failures = threshold)", "Pass"]],
      [2.3, 1.2, 2.2, 0.6], size=10, center_cols=(1, 3))
para(f"In total {LINKS['bb_wb_tests']} automated test cases cover this function (6 paths, 7 classes, 18 boundary values), "
     "and all pass. No defect was found in this function; the defects found elsewhere are listed in Section 3.4.")
h2("9.4 Performance Evaluation")
m = BENCH["machine"]
para(f"Performance was measured with `docs/build/benchmark.py` on the development laptop ({m['cpu']}, {m['ram_gb']} GB RAM, "
     f"{m['os']}, Python {m['python']}, {m['database']}). The script starts a separate server against the test database, "
     "uploads each file three times and calls each read endpoint 30 times; medians are reported.")
bw = BENCH["ingest_real_web"]
table("Response time and throughput of log ingestion",
      ["Input", "Lines", "Size", "Time (median)", "Throughput", "Alerts"],
      [["Synthetic auth.log", f"{b10['lines']:,}", f"{b10['bytes'] / 2**20:.2f} MB", f"{b10['median_wall_s']:.2f} s",
        f"{b10['lines_per_s']:,.0f} lines/s", f"{b10['alerts']}"],
       ["Real web access log", f"{bw['lines']:,}", f"{bw['bytes'] / 2**20:.2f} MB", f"{bw['median_wall_s']:.2f} s",
        f"{bw['lines_per_s']:,.0f} lines/s", f"{bw['alerts']}"]],
      [1.6, 0.8, 0.8, 1.1, 1.2, 0.7], size=10, center_cols=(1, 2, 3, 4, 5))
table(f"API response times (database holding {BENCH['events_in_db']:,} events)",
      ["Endpoint", "Median", "95th percentile", "Maximum"],
      [[k, ms(v["median"]), ms(v["p95"]), ms(v["max"])] for k, v in BENCH["api_ms"].items()]
      + [["POST /api/auth/login (bcrypt cost 12)", ms(BENCH["login_ms"]["median"]), ms(BENCH["login_ms"]["p95"]), "—"]],
      [2.8, 1.1, 1.3, 1.1], size=10, center_cols=(1, 2, 3))
table("Memory and CPU usage of the application process",
      ["Measure", "Value"],
      [["Memory after start-up", f"{BENCH['idle_rss_mb']:.0f} MB"],
       ["Peak memory while ingesting the real web log", f"{bw['peak_rss_mb']:.0f} MB"],
       ["CPU while ingesting (median)", f"{b10['median_cpu_percent']:.0f}% of one core"]],
      [3.5, 2.0], center_cols=(1,))
para(f"Every requirement is met with a wide margin: 10,000 lines in {b10['median_wall_s']:.2f} s against a 5 s target, read "
     f"endpoints in at most {api_max:.0f} ms median against 500 ms, and at most {bw['peak_rss_mb']:.0f} MB of memory against "
     "500 MB. Ingestion uses one CPU core because one upload is processed in one request. Sign-in takes about 0.2 s by "
     "design, since bcrypt is deliberately slow to resist password guessing. Event search slows as the table grows, "
     "because a text search with ILIKE scans the messages; a full-text index is the next step if data grows large.")

# ================================================================== Chapter 10
chapter("Chapter 10: Conclusion")
bullets([
    ("Problem addressed: ", "small security teams search server logs by hand, miss attacks that only show over time, and "
                            "cannot afford commercial SIEMs."),
    ("Software developed: ", "a web application (FastAPI, PostgreSQL, React) that ingests three log formats, normalizes "
                             "them, runs five sliding-window rules mapped to MITRE ATT&CK, and supports alert triage with roles."),
    ("SDLC model used: ", "the incremental model: design at Lab Evaluation 1, then three tested increments; defects found "
                          "in each increment were fixed and regression-tested before the next."),
    ("Planning: ", f"Basic COCOMO estimated {CB['effort_pm']:.2f} person-months for {SIZE['delivered_sloc']:,} SLOC; CPM "
                   f"gave a {CPM['project_days']}-day schedule with critical path {'-'.join(CPM['critical_path'])}."),
    ("Testing performed: ", f"{LINKS['tests_total']} automated unit and integration tests, system and acceptance testing in "
                            "the browser, alpha testing in-house, white-box testing (cyclomatic complexity 6, six basis "
                            "paths) and black-box testing (7 equivalence classes, 18 boundary values)."),
    ("Major results: ", f"all functional requirements accepted; 10,000 lines analysed in {b10['median_wall_s']:.2f} s; "
                        f"API reads under {api_max:.0f} ms median; under {bw['peak_rss_mb']:.0f} MB of memory."),
])
h2("Limitations")
bullets([
    "Logs are uploaded as files; there is no real-time collection from servers.",
    "Rules look within one uploaded file; attacks spread across files or servers are not correlated.",
    "Rules are fixed patterns with fixed thresholds; new attack types need new rules.",
    "Classic syslog lines have no year or timezone, so the year is supplied at upload and times are assumed to be UTC.",
    "Beta testing with outside users and formal user interviews have not been done yet.",
    ("Deployment: ", "the Docker files were " + ("built and run successfully." if LINKS["docker_verified"]
                     else "written but not yet run on our machine; the application was tested running directly with a local PostgreSQL.")),
])
h2("Future Scope")
bullets([
    "Real-time ingestion through syslog forwarding or a lightweight agent.",
    "Correlation across files and hosts, and alert de-duplication over time.",
    "Rules written in the Sigma format, and a machine-learning detector (built in the team's Machine Learning course "
    "project) as an additional detector.",
    "Multi-factor authentication, alert assignment to analysts, and e-mail or chat notifications.",
    "Full-text search indexes for large event tables, and continuous integration that runs the tests on every commit.",
])

# ------------------------------------------------------------------ references
chapter("References")
refs = [
    "B. W. Boehm, Software Engineering Economics. Englewood Cliffs, NJ: Prentice-Hall, 1981.",
    "R. S. Pressman and B. R. Maxim, Software Engineering: A Practitioner's Approach, 9th ed. McGraw-Hill, 2019.",
    "T. J. McCabe, \"A complexity measure,\" IEEE Transactions on Software Engineering, vol. SE-2, no. 4, pp. 308–320, 1976.",
    "I. Sommerville, Software Engineering, 10th ed. Pearson, 2015.",
    "MITRE Corporation, \"MITRE ATT&CK Enterprise Matrix.\" [Online]. Available: https://attack.mitre.org/",
    "FastAPI documentation. [Online]. Available: https://fastapi.tiangolo.com/",
    "React documentation. [Online]. Available: https://react.dev/",
    "PostgreSQL 18 documentation. [Online]. Available: https://www.postgresql.org/docs/18/",
    "J. Arkko, M. Cotton and L. Vegoda, \"IPv4 Address Blocks Reserved for Documentation,\" RFC 5737, IETF, 2010.",
    "Government of India, The Digital Personal Data Protection Act, 2023.",
]
for i, ref in enumerate(refs, start=1):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.4)
    p.paragraph_format.first_line_indent = Inches(-0.4)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.15
    p.add_run(f"[{i}]\t{ref}")

# ------------------------------------------------------------------ footer page numbers (cover excluded)
first = doc.sections[0]
first.different_first_page_header_footer = True
for sec in doc.sections:
    fp = sec.footer.paragraphs[0]
    if sec is first:
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        field(fp, "PAGE", "1")
OUT.parent.mkdir(parents=True, exist_ok=True)
doc.save(OUT)
print("saved", OUT, "| figures:", counter["Figure"], "tables:", counter["Table"])
