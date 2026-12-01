"""Diagrams for the slides and report: CFG, AoN, AoA, Gantt.  Run: python docs/build/figures.py"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch  # noqa: E402

HERE = Path(__file__).resolve().parent
FIG = HERE.parent / "figures"
FIG.mkdir(exist_ok=True)
PLAN = json.loads((HERE / "planning.json").read_text(encoding="utf-8"))

NAVY, ACCENT, MUTED, LINE, RED = "#0F172A", "#0284C7", "#64748B", "#94A3B8", "#DC2626"
plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 11})


def arrow(ax, a, b, color=NAVY, lw=1.4, style="-|>", ls="-", rad=0.0, shrinkA=0, shrinkB=0):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=13, color=color, lw=lw, linestyle=ls,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=shrinkA, shrinkB=shrinkB))


def save(fig, name):
    fig.savefig(FIG / name, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- control flow graph
def cfg():
    r = 0.26
    pos = {1: (0, 0), 3: (0, -1.25), 5: (0, -2.5), 7: (0, -3.75), 9: (0, -5.0), 11: (0, -6.25),
           2: (1.9, 0), 4: (1.9, -1.25), 6: (1.9, -2.5), 8: (1.9, -3.75), 10: (1.9, -5.0), 12: (1.9, -7.4)}
    code = {1: "if threshold < 1", 3: "if failures < 0", 5: "if failures < threshold",
            7: "if failures < 2 × threshold", 9: "if failures < 4 × threshold", 11: "return CRITICAL",
            2: "raise ValueError", 4: "raise ValueError", 6: "return None", 8: "return MEDIUM",
            10: "return HIGH", 12: "exit"}
    decisions = {1, 3, 5, 7, 9}
    fig, ax = plt.subplots(figsize=(7.4, 8.2))
    ax.set_aspect("equal")
    ax.axis("off")
    # edges: decision chain (False) and True branches
    for d in (1, 3, 5, 7, 9):
        below = {1: 3, 3: 5, 5: 7, 7: 9, 9: 11}[d]
        right = d + 1
        (x0, y0), (x1, y1) = pos[d], pos[below]
        arrow(ax, (x0, y0 - r), (x1, y1 + r))
        ax.text(x0 + 0.08, (y0 + y1) / 2, "F", color=MUTED, fontsize=10, va="center")
        (x2, y2) = pos[right]
        arrow(ax, (x0 + r, y0), (x2 - r, y2))
        ax.text((x0 + x2) / 2, y0 + 0.08, "T", color=MUTED, fontsize=10, ha="center")
    # each terminal node to exit, as separate edges routed on the right
    ex, ey = pos[12]
    for i, n in enumerate((2, 4, 6, 8, 10)):
        x, y = pos[n]
        lane = 2.75 + 0.17 * (4 - i)
        end_y = ey + 0.17 - 0.085 * i
        ax.plot([x + r, lane, lane], [y, y, end_y], color=NAVY, lw=1.3)
        arrow(ax, (lane, end_y), (ex + r * 0.97, end_y), lw=1.3)
    arrow(ax, (pos[11][0] + r * 0.7, pos[11][1] - r * 0.7), (ex - r * 0.75, ey + r * 0.65))
    for n, (x, y) in pos.items():
        fill = "#E0F2FE" if n in decisions else ("#F1F5F9" if n != 12 else "#E2E8F0")
        ax.add_patch(Circle((x, y), r, facecolor=fill, edgecolor=ACCENT if n in decisions else NAVY, lw=1.6, zorder=3))
        ax.text(x, y, str(n), ha="center", va="center", fontsize=12, fontweight="bold", color=NAVY, zorder=4)
        if n in decisions or n == 11:
            ax.text(x - r - 0.1, y, code[n], ha="right", va="center", fontsize=10.5,
                    family="Consolas", color=NAVY if n in decisions else MUTED)
        else:
            ax.text(x, y - r - 0.13, code[n], ha="center", va="top", fontsize=9.5, family="Consolas", color=MUTED)
    ax.set_xlim(-3.2, 3.7)
    ax.set_ylim(-8.0, 0.55)
    save(fig, "cfg.png")


# ---------------------------------------------------------------- AoN network
AON_POS = {"A": (0, 0), "B": (1, 0), "C": (2, 1.25), "D": (2, 0), "E": (2, -1.25), "F": (3, -0.6),
           "G": (4, -0.6), "H": (5, 0), "I": (6, 0.65), "J": (6, -0.65), "K": (7, 0)}


def aon():
    acts = {a["id"]: a for a in PLAN["cpm"]["activities"]}
    crit = set(PLAN["cpm"]["critical_path"])
    w, h, sx, sy = 0.78, 0.86, 1.55, 1.25
    fig, ax = plt.subplots(figsize=(13, 5.4))
    ax.axis("off")
    ax.set_aspect("equal")

    def centre(a):
        x, y = AON_POS[a]
        return x * sx, y * sy

    for a, act in acts.items():
        for p in act["pred"]:
            (x0, y0), (x1, y1) = centre(p), centre(a)
            on_cp = a in crit and p in crit and acts[p]["ef"] == act["es"]
            arrow(ax, (x0 + w / 2, y0), (x1 - w / 2, y1), color=RED if on_cp else LINE, lw=2.4 if on_cp else 1.3)
    for a, act in acts.items():
        x, y = centre(a)
        c = a in crit
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.06",
                                    facecolor="#FEF2F2" if c else "white", edgecolor=RED if c else NAVY,
                                    lw=2.0 if c else 1.2, zorder=3))
        ax.plot([x - w / 2, x + w / 2], [y + h / 6, y + h / 6], color=LINE, lw=0.8, zorder=4)
        ax.plot([x - w / 2, x + w / 2], [y - h / 6, y - h / 6], color=LINE, lw=0.8, zorder=4)
        for xi in (x - w / 6, x + w / 6):
            ax.plot([xi, xi], [y + h / 6, y + h / 2], color=LINE, lw=0.8, zorder=4)
            ax.plot([xi, xi], [y - h / 2, y - h / 6], color=LINE, lw=0.8, zorder=4)
        top = (act["es"], act["days"], act["ef"])
        bottom = (act["ls"], act["slack"], act["lf"])
        for i, (t, b) in enumerate(zip(top, bottom)):
            xi = x - w / 3 + i * w / 3
            ax.text(xi, y + h / 3, str(t), ha="center", va="center", fontsize=10, zorder=5)
            ax.text(xi, y - h / 3, str(b), ha="center", va="center", fontsize=10, zorder=5,
                    color=RED if (i == 1 and b == 0) else NAVY)
        ax.text(x, y, a, ha="center", va="center", fontsize=15, fontweight="bold", color=RED if c else NAVY, zorder=5)
    # legend box
    lx, ly = 7.0 * sx - 0.35, -1.55 * sy
    ax.add_patch(FancyBboxPatch((lx - w / 2, ly - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.06",
                                facecolor="white", edgecolor=MUTED, lw=1.0))
    for i, (t, b) in enumerate(zip(("ES", "Dur", "EF"), ("LS", "Slack", "LF"))):
        xi = lx - w / 3 + i * w / 3
        ax.text(xi, ly + h / 3, t, ha="center", va="center", fontsize=8, color=MUTED)
        ax.text(xi, ly - h / 3, b, ha="center", va="center", fontsize=8, color=MUTED)
    ax.text(lx, ly, "Activity", ha="center", va="center", fontsize=8.5, color=MUTED)
    ax.set_xlim(-0.6, 7 * sx + 0.6)
    ax.set_ylim(-2.25 * sy, 1.75 * sy)
    save(fig, "aon.png")


# ---------------------------------------------------------------- AoA network
def aoa():
    acts = {a["id"]: a for a in PLAN["cpm"]["activities"]}
    crit = set(PLAN["cpm"]["critical_path"])
    # event nodes: 1 start ... 10 finish ; dummies: 4->5 (E before F), 9->8 (J before K)
    nodes = {1: (0, 0), 2: (1.6, 0), 3: (3.2, 0), 4: (4.6, -1.3), 5: (4.8, 0), 6: (6.4, 0), 7: (8.0, 0),
             8: (9.6, 0), 9: (9.6, -1.3), 10: (11.2, 0)}
    edges = [("A", 1, 2), ("B", 2, 3), ("C", 3, 7), ("D", 3, 5), ("E", 3, 4), ("F", 5, 6), ("G", 6, 7),
             ("H", 7, 8), ("I", 8, 10), ("J", 8, 9), ("K", 10, None)]
    # K needs I and J: I ends at 10?  Use 8->10 (I), 8->9 (J), dummy 9->10, K 10->11
    nodes[11] = (12.8, 0)
    edges[-1] = ("K", 10, 11)
    dummies = [(4, 5), (9, 10)]
    fig, ax = plt.subplots(figsize=(13, 4.2))
    ax.axis("off")
    ax.set_aspect("equal")
    r = 0.3
    for name, u, v in edges:
        (x0, y0), (x1, y1) = nodes[u], nodes[v]
        rad = -0.5 if name == "C" else 0.0
        c = name in crit
        arrow(ax, (x0, y0), (x1, y1), color=RED if c else NAVY, lw=2.3 if c else 1.3, rad=rad, shrinkA=13, shrinkB=13)
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        label, ha, va = f"{name} ({acts[name]['days']})", "center", "bottom"
        if name == "C":
            mx, my = (x0 + x1) / 2, 1.27
        elif name == "E":
            mx, my, ha, va = mx - 0.2, my - 0.1, "right", "center"
        elif name == "J":
            mx, ha, va = mx + 0.22, "left", "center"
        else:
            my += 0.2
        ax.text(mx, my, label, ha=ha, va=va, fontsize=11, fontweight="bold", color=RED if c else NAVY)
    for u, v in dummies:
        (x0, y0), (x1, y1) = nodes[u], nodes[v]
        arrow(ax, (x0, y0), (x1, y1), color=MUTED, lw=1.2, ls="--", shrinkA=13, shrinkB=13)
        ax.text((x0 + x1) / 2 + 0.25, (y0 + y1) / 2 - 0.1, "dummy", fontsize=8.5, color=MUTED, ha="left")
    for n, (x, y) in nodes.items():
        ax.add_patch(Circle((x, y), r, facecolor="white", edgecolor=NAVY, lw=1.5, zorder=3))
        ax.text(x, y, str(n), ha="center", va="center", fontsize=11, fontweight="bold", zorder=4)
    ax.set_xlim(-0.6, 13.4)
    ax.set_ylim(-1.9, 1.75)
    save(fig, "aoa.png")


# ---------------------------------------------------------------- Gantt chart
def gantt():
    acts = PLAN["cpm"]["activities"]
    fig, ax = plt.subplots(figsize=(11, 4.8))
    for i, a in enumerate(acts):
        y = len(acts) - 1 - i
        ax.barh(y, a["days"], left=a["es"], height=0.55, color=RED if a["critical"] else ACCENT, zorder=3)
        if a["slack"]:
            ax.barh(y, a["slack"], left=a["ef"], height=0.55, color="none", edgecolor=LINE, hatch="///", lw=0.8, zorder=2)
        ax.text(a["es"] + a["days"] / 2, y, str(a["days"]), ha="center", va="center", color="white", fontsize=9,
                fontweight="bold", zorder=4)
    ax.set_yticks(range(len(acts)))
    ax.set_yticklabels([f"{a['id']}  {a['name']}" for a in reversed(acts)], fontsize=9.5)
    ax.set_xlabel("Working day")
    ax.set_xlim(0, PLAN["cpm"]["project_days"])
    ax.set_xticks(range(0, PLAN["cpm"]["project_days"] + 1, 5))
    ax.grid(axis="x", color="#E2E8F0", zorder=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=RED, label="Critical activity"), Patch(color=ACCENT, label="Non-critical"),
                       Patch(facecolor="none", edgecolor=LINE, hatch="///", label="Slack")],
              loc="upper right", frameon=False, fontsize=9)
    save(fig, "gantt.png")


# ---------------------------------------------------------------- UML use-case diagram
def usecase():
    from matplotlib.patches import Ellipse, Rectangle
    fig, ax = plt.subplots(figsize=(8.4, 9.2))
    ax.set_xlim(0, 12.4)
    ax.set_ylim(0, 14.2)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.add_patch(Rectangle((2.7, 0.3), 9.5, 13.6, facecolor="#F8FAFC", edgecolor=MUTED, lw=1.3))
    ax.text(7.45, 13.55, "Security Log Analyzer", ha="center", fontsize=12.5, fontweight="bold", color=NAVY)

    def actor(x, y, name):
        ax.add_patch(Circle((x, y + 1.0), 0.27, facecolor="white", edgecolor=NAVY, lw=1.5))
        ax.plot([x, x], [y + 0.73, y], color=NAVY, lw=1.5)
        ax.plot([x - 0.42, x + 0.42], [y + 0.45, y + 0.45], color=NAVY, lw=1.5)
        ax.plot([x, x - 0.35], [y, y - 0.55], color=NAVY, lw=1.5)
        ax.plot([x, x + 0.35], [y, y - 0.55], color=NAVY, lw=1.5)
        ax.text(x, y - 0.8, name, ha="center", va="top", fontsize=11, fontweight="bold", color=NAVY)
        return (x + 0.45, y + 0.45)

    analyst = actor(1.15, 9.4, "Security\nAnalyst")
    admin = actor(1.15, 3.2, "Administrator")
    ax.add_patch(FancyArrowPatch((1.15, 4.55), (1.15, 7.55), arrowstyle="-|>,head_length=0.55,head_width=0.32",
                                 mutation_scale=18, facecolor="white", edgecolor=NAVY, lw=1.3))
    ax.text(1.3, 6.3, "generalization", rotation=90, fontsize=8.5, color=MUTED, va="center")

    w, h = 3.0, 0.82
    left = {"UC1": (5.0, 12.7, "UC-1 Sign in"), "UC2": (5.0, 11.5, "UC-2 Upload\nlog file"),
            "UC7": (5.0, 10.3, "UC-7 View\ndashboard"), "UC8": (5.0, 9.1, "UC-8 Browse and\nsearch events"),
            "UC9": (5.0, 7.9, "UC-9 Investigate and\ntriage alert"), "UC10": (5.0, 6.7, "UC-10 Run attack\nsimulator"),
            "UC11": (5.0, 4.5, "UC-11 Tune\ndetection rules"), "UC12": (5.0, 3.2, "UC-12 Manage\nuser accounts"),
            "UC13": (5.0, 1.9, "UC-13 Delete\na log file")}
    right = {"UC3": (9.85, 12.7, "UC-3 Detect\nlog format"), "UC4": (9.85, 10.3, "UC-4 Normalize\nevents"),
             "UC5": (9.85, 8.2, "UC-5 Run\ndetection rules"), "UC6": (9.85, 6.1, "UC-6 Map alert to\nMITRE ATT&CK")}
    for key, (x, y, label) in {**left, **right}.items():
        ax.add_patch(Ellipse((x, y), w, h, facecolor="#E0F2FE", edgecolor="#0369A1", lw=1.3, zorder=3))
        ax.text(x, y, label, ha="center", va="center", fontsize=9.2, color=NAVY, zorder=4, linespacing=1.05)
    for key in ("UC1", "UC2", "UC7", "UC8", "UC9", "UC10"):
        x, y, _ = left[key]
        ax.plot([analyst[0], x - w / 2], [analyst[1], y], color=NAVY, lw=1.0, zorder=2)
    for key in ("UC11", "UC12", "UC13"):
        x, y, _ = left[key]
        ax.plot([admin[0], x - w / 2], [admin[1], y], color=NAVY, lw=1.0, zorder=2)

    def dep(a, b, label, start, end, lx, ly):
        arrow(ax, start, end, color=MUTED, lw=1.1, ls=(0, (4, 3)), style="->")
        ax.text(lx, ly, label, fontsize=8.5, color=MUTED, ha="center", va="center",
                bbox=dict(facecolor="#F8FAFC", edgecolor="none", pad=0.5), zorder=5)

    uc = {**left, **right}
    # UC-3 extends UC-2 (arrow from the extension to the base use case)
    dep("UC3", "UC2", "«extend»", (uc["UC3"][0] - w / 2, uc["UC3"][1] - 0.1), (uc["UC2"][0] + w / 2, uc["UC2"][1] + 0.1), 7.45, 12.25)
    dep("UC2", "UC4", "«include»", (uc["UC2"][0] + w / 2, uc["UC2"][1] - 0.1), (uc["UC4"][0] - w / 2 + 0.1, uc["UC4"][1] + 0.15), 7.45, 10.95)
    dep("UC10", "UC4", "«include»", (uc["UC10"][0] + w / 2, uc["UC10"][1] + 0.1), (uc["UC4"][0] - w / 2 + 0.25, uc["UC4"][1] - 0.25), 7.3, 7.6)
    dep("UC4", "UC5", "«include»", (uc["UC4"][0], uc["UC4"][1] - h / 2), (uc["UC5"][0], uc["UC5"][1] + h / 2), 10.55, 9.25)
    dep("UC5", "UC6", "«include»", (uc["UC5"][0], uc["UC5"][1] - h / 2), (uc["UC6"][0], uc["UC6"][1] + h / 2), 10.55, 7.15)
    save(fig, "usecase.png")


if __name__ == "__main__":
    usecase()
    cfg()
    aon()
    aoa()
    gantt()
    print("figures written to", FIG)
