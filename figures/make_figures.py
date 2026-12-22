#!/usr/bin/env python3
"""Rebuild every SVG figure in "The Pro Enough Guide to Computer Architecture & Operating Systems".

Run from the repo root:
  uv run --no-project --with numpy --with matplotlib python figures/make_figures.py
The schedule and Bobbin figures run the real simulators; the memory figure reads
code/c/results_m5max.txt. Palette: blue and orange plus ink and gray, always with a
second cue (label, hatch, marker or dash), so nothing depends on color alone.
"""
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "code/thimble"), str(HERE.parent / "code/sims")]
BLUE, ORANGE, INK, GRAY = "#2563eb", "#ea580c", "#0f172a", "#64748b"
LBLUE, LORANGE, LGRAY = "#dbeafe", "#ffedd5", "#f1f5f9"
plt.rcParams.update({
    "svg.fonttype": "path", "font.size": 10.5, "axes.edgecolor": INK, "axes.labelcolor": INK,
    "xtick.color": INK, "ytick.color": INK, "text.color": INK, "axes.spines.top": False,
    "axes.spines.right": False, "legend.frameon": False, "lines.linewidth": 2, "hatch.linewidth": 0.8})


def save(fig, name):
    fig.savefig(HERE / f"{name}.svg", bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    print("wrote", name)

def canvas(w, h, xmax, ymax):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, xmax); ax.set_ylim(0, ymax); ax.axis("off")
    return fig, ax

def box(ax, x, y, w, h, text="", fc="white", ec=INK, size=10, hatch=None, weight="normal", lw=1.2):
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=lw, hatch=hatch))
    if text:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, weight=weight)

def line(ax, pts, color=INK, lw=1.4, ls="-", arrow=True):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, solid_capstyle="butt")
    if arrow:
        ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=11, color=color,
                                     lw=0.1, shrinkA=0, shrinkB=0))

def dot(ax, x, y):
    ax.add_patch(Circle((x, y), 0.06, color=INK))


def nand():
    fig, ax = canvas(5.6, 4.1, 10, 7.4)
    def mos(x, y, label, pmos):
        """Vertical switch from (x, y+.7) to (x, y-.7); gate wire on the left."""
        line(ax, [(x, y + .9), (x, y + .45), (x - .35, y + .45)], arrow=False)
        line(ax, [(x, y - .9), (x, y - .45), (x - .35, y - .45)], arrow=False)
        line(ax, [(x - .35, y + .6), (x - .35, y - .6)], lw=3, color=BLUE if pmos else ORANGE, arrow=False)
        line(ax, [(x - .55, y + .5), (x - .55, y - .5)], arrow=False)
        end = x - .55
        if pmos:
            ax.add_patch(Circle((x - .68, y), .13, fc="white", ec=INK, lw=1.3)); end = x - .81
        line(ax, [(x - 1.35, y), (end, y)], arrow=False)
        ax.text(x - 1.45, y, label, ha="right", va="center", weight="bold")
    line(ax, [(2.3, 6.8), (6.3, 6.8)], lw=2.2, arrow=False)
    ax.text(4.3, 7.05, "supply (1)", ha="center")
    for x, l in ((2.9, "A"), (5.7, "B")):
        mos(x, 5.8, l, True)
        line(ax, [(x, 6.7), (x, 6.8)], arrow=False); line(ax, [(x, 4.9), (x, 4.6)], arrow=False)
    line(ax, [(2.9, 4.6), (5.7, 4.6)], arrow=False)
    line(ax, [(4.3, 4.6), (4.3, 3.9)], arrow=False)
    dot(ax, 4.3, 4.6); dot(ax, 4.3, 4.2)
    line(ax, [(4.3, 4.2), (7.2, 4.2)]); ax.text(7.35, 4.2, "output = NAND(A, B)", va="center", weight="bold", clip_on=False)
    mos(4.3, 3.0, "A", False); mos(4.3, 1.2, "B", False)
    line(ax, [(3.5, .3), (5.1, .3)], lw=2.2, arrow=False)
    ax.text(5.25, .3, "ground (0)", va="center")
    ax.text(6.9, 6.1, "PMOS pair (circle on gate):\neither one on pulls up to 1", va="center", color=BLUE, clip_on=False)
    ax.text(5.3, 2.1, "NMOS chain:\nboth must be on\nto pull down to 0", va="center", color=ORANGE)
    save(fig, "nand")


def formats():
    rows = [("R", [("funct7", 7), ("rs2", 5), ("rs1", 5), ("funct3", 3), ("rd", 5), ("opcode", 7)], "add, sub, and"),
            ("I", [("imm[11:0]", 12), ("rs1", 5), ("funct3", 3), ("rd", 5), ("opcode", 7)], "addi, lw, jalr"),
            ("S", [("imm[11:5]", 7), ("rs2", 5), ("rs1", 5), ("funct3", 3), ("imm[4:0]", 5), ("opcode", 7)], "sw, sb"),
            ("B", [("imm[12|10:5]", 7), ("rs2", 5), ("rs1", 5), ("funct3", 3), ("imm[4:1|11]", 5), ("opcode", 7)], "beq, blt"),
            ("U", [("imm[31:12]", 20), ("rd", 5), ("opcode", 7)], "lui, auipc"),
            ("J", [("imm[20|10:1|11|19:12]", 20), ("rd", 5), ("opcode", 7)], "jal")]
    fig, ax = canvas(7.4, 3.3, 40.5, 7.2)
    for i, (name, fields, use) in enumerate(rows):
        y, x = 5.3 - i, 2
        ax.text(.8, y + .36, name, ha="center", va="center", weight="bold", fontsize=12)
        for label, bits in fields:
            reg = label in ("rd", "rs1", "rs2")
            size = 6.6 if len(label) > 9 and bits <= 7 else 8.6
            box(ax, x, y, bits, .72, label, fc=LBLUE if reg else "white", size=size, weight="bold" if reg else "normal")
            x += bits
        ax.text(34.6, y + .36, use, va="center", fontsize=9)
    for bit in (31, 25, 20, 15, 12, 7, 0):
        ax.text(2 + 31 - bit + .5, 6.3, str(bit), ha="center", fontsize=8.5, color=GRAY)
    ax.text(.8, 6.3, "bit", ha="center", fontsize=8.5, color=GRAY)
    save(fig, "formats")


def datapath():
    fig, ax = canvas(8.0, 4.4, 20, 11.2)
    def mux(x, y, h):
        ax.add_patch(Polygon([(x, y), (x + .6, y + .4), (x + .6, y + h - .4), (x, y + h)], fc=LORANGE, ec=INK, lw=1.2))
        ax.text(x + .3, y + h / 2, "mux", rotation=90, ha="center", va="center", fontsize=8)
    box(ax, .3, 4.6, .9, 1.8, "pc", LGRAY, weight="bold")
    box(ax, 2.2, 4.3, 2.2, 2.4, "instruction\nmemory", LBLUE, size=8.8)
    box(ax, 6.3, 4.3, 2.4, 2.8, "register\nfile", LGRAY)
    box(ax, 6.3, 2.1, 2.4, 1.1, "immediate\nbuilder", size=8.5)
    mux(9.9, 3.3, 2.0)
    ax.add_patch(Polygon([(11.5, 3.6), (13.1, 4.5), (13.1, 6.3), (11.5, 7.2), (11.5, 5.8), (11.9, 5.4), (11.5, 5.0)], fc=LBLUE, ec=INK, lw=1.2))
    ax.text(12.45, 5.4, "ALU", ha="center", va="center", weight="bold")
    box(ax, 14.3, 4.3, 2.3, 2.5, "", LBLUE); ax.text(15.5, 6.05, "data\nmemory", ha="center", va="center", fontsize=8.8)
    mux(17.9, 4.2, 2.2)
    line(ax, [(1.2, 5.5), (2.2, 5.5)])
    line(ax, [(4.4, 5.5), (6.3, 5.5)])
    dot(ax, 5.4, 5.5); line(ax, [(5.4, 5.5), (5.4, 2.65), (6.3, 2.65)])
    line(ax, [(8.7, 6.5), (11.5, 6.5)])
    line(ax, [(8.7, 4.8), (9.9, 4.8)]); line(ax, [(8.7, 2.65), (9.3, 2.65), (9.3, 3.8), (9.9, 3.8)])
    dot(ax, 9.3, 4.8); line(ax, [(9.3, 4.8), (9.3, 7.6), (13.7, 7.6), (13.7, 6.5), (14.3, 6.5)])
    ax.text(11.3, 7.75, "store data", ha="center", fontsize=7.5)
    line(ax, [(10.5, 4.3), (11.5, 4.3)])
    line(ax, [(13.1, 5.4), (14.3, 5.4)]); ax.text(14.4, 5.4, "addr", va="center", fontsize=7.5)
    line(ax, [(16.6, 5.7), (17.9, 5.7)])
    dot(ax, 13.6, 5.4); line(ax, [(13.6, 5.4), (13.6, 3.6), (17.2, 3.6), (17.2, 4.8), (17.9, 4.8)])
    ax.text(15.4, 3.75, "ALU result", ha="center", fontsize=8.5)
    line(ax, [(18.5, 5.3), (19.2, 5.3), (19.2, 1.2), (5.0, 1.2), (5.0, 4.7), (6.3, 4.7)])
    ax.text(12.5, 1.35, "write back to rd", ha="center", fontsize=8.5)
    # next pc
    box(ax, .3, 1.9, 2.6, 1.3, "next pc:\n+4 or target", LORANGE, size=8)
    line(ax, [(.75, 3.2), (.75, 4.6)]); line(ax, [(1.7, 5.5), (1.7, 3.2)]); dot(ax, 1.7, 5.5)
    # control
    box(ax, 6.0, 9.2, 8.2, 1.2, "control: a table indexed\nby opcode and funct", "white", ORANGE, lw=1.8, size=9.5)
    line(ax, [(5.4, 5.5), (5.4, 9.8), (6.0, 9.8)])
    for x, y in ((7.5, 7.1), (10.2, 5.1), (12.4, 6.7), (15.4, 6.8)):
        line(ax, [(x if x != 15.4 else 14.0, 9.2), (x if x != 15.4 else 14.0, 8.5), (x, 8.5), (x, y)] if x == 15.4 else [(x, 9.2), (x, y)], ORANGE, 1.2, "--")
    line(ax, [(14.2, 9.8), (18.2, 9.8), (18.2, 6.2)], ORANGE, 1.2, "--")
    save(fig, "datapath")


def pipeline():
    prog = [("lw   t0, 0(s0)", 0, None), ("add  s2, s2, t0", 1, 3), ("addi s0, s0, 4", 2, 3), ("addi s1, s1, -1", 4, None)]
    fig, ax = canvas(7.2, 2.9, 12.6, 5.6)
    for c in range(9):
        ax.text(3.95 + c, 5.15, str(c + 1), ha="center", color=GRAY)
    ax.text(3.2, 5.15, "cycle", ha="right", color=GRAY)
    for r, (text, start, stall) in enumerate(prog):
        y = 4.05 - r * 1.2
        ax.text(0, y + .4, text, va="center", family="monospace", fontsize=9.5)
        c = start
        for stage in ("IF", "ID", "EX", "MEM", "WB"):
            if stall is not None and c == stall:
                box(ax, 3.5 + c, y, .9, .8, "wait", LORANGE, ORANGE, hatch=None, size=8.5)
                ax.add_patch(Rectangle((3.5 + c, y), .9, .8, fc="none", ec=ORANGE, hatch="///", lw=1.2, alpha=.45))
                c += 1
            box(ax, 3.5 + c, y, .9, .8, stage, LBLUE if stage in ("EX", "MEM") else "white", size=9.5)
            c += 1
    ax.add_patch(FancyArrowPatch((3.5 + 3.9, 4.05), (3.5 + 4.15, 3.65), arrowstyle="-|>", mutation_scale=13, color=BLUE, lw=2.2, shrinkA=0, shrinkB=0))
    ax.text(8.65, 4.42, "loaded value forwarded to EX", color=BLUE, fontsize=9.5, va="center")
    save(fig, "pipeline")


def cache():
    fig, ax = canvas(7.2, 3.9, 20, 10.6)
    ax.text(0, 9.75, "address 0x80001234", family="monospace", weight="bold", va="center")
    for x, w, t, fc in ((6.3, 6.6, "tag = 0x400009", LBLUE), (12.9, 3.4, "index = 3", LORANGE), (16.3, 3.4, "offset = 4", "white")):
        box(ax, x, 9.2, w, 1.1, t, fc)
    for x, t in ((9.6, "23 bits"), (14.6, "5 bits"), (18, "4 bits")):
        ax.text(x, 8.8, t, ha="center", va="center", fontsize=8.5, color=GRAY)
    for w, x0 in ((0, 1.8), (1, 10.6)):
        ax.text(x0 + 3.6, 7.75, f"way {w}", ha="center", weight="bold")
        for i, row in enumerate(("set 2", "set 3", "set 4")):
            y = 6.4 - i * 1.0
            hot = i == 1
            tag = ("0x400009" if w == 0 else "0x400019") if hot else ""
            box(ax, x0, y, 2.7, .9, tag, LORANGE if hot else "white", size=9, weight="bold" if hot else "normal")
            box(ax, x0 + 2.7, y, 4.5, .9, "16 bytes of data" if hot else "", LORANGE if hot else "white", size=9)
            if w == 0:
                ax.text(1.6, y + .45, row, ha="right", va="center", fontsize=9, weight="bold" if hot else "normal")
        ax.text(x0 + 1.35, 4.05, "...", ha="center")
    line(ax, [(14.6, 8.5), (14.6, 8.25), (19.2, 8.25), (19.2, 5.85), (17.85, 5.85)], ORANGE)
    ax.text(19.35, 7.1, "pick\nset", fontsize=9, color=ORANGE, va="center", clip_on=False)
    for x, res, ok in ((3.15, "tags equal: HIT", True), (11.95, "not equal", False)):
        line(ax, [(x, 5.4), (x, 2.7)], BLUE)
        ax.add_patch(Circle((x, 2.2), .5, fc="white", ec=BLUE, lw=1.8)); ax.text(x, 2.2, "=?", ha="center", va="center")
        ax.text(x + .8, 2.2, res, va="center", weight="bold" if ok else "normal")
    ax.text(0, .7, "The address's tag goes to both comparators at once. On a hit, the offset picks the bytes.", fontsize=9.5, va="center")
    save(fig, "cache")


def sv32():
    fig, ax = canvas(7.2, 4.0, 20, 11)
    ax.text(0, 9.9, "virtual\n0x00403A10", va="center", family="monospace", fontsize=9.5)
    for x, w, t in ((4, 4.6, "VPN[1] = 1"), (8.6, 4.6, "VPN[0] = 3"), (13.2, 5.4, "offset = 0xA10")):
        box(ax, x, 9.3, w, 1.2, t, LORANGE if "off" in t else LBLUE)
    for x, t in ((6.3, "10 bits"), (10.9, "10 bits"), (15.9, "12 bits")):
        ax.text(x, 10.75, t, ha="center", color=GRAY, fontsize=8.5)
    def table(x, title, base, hot, text):
        ax.text(x + 2.1, 7.9, title, ha="center", weight="bold", fontsize=9.5)
        for i in range(4):
            box(ax, x, 6.8 - i * .85, 4.2, .8, text if i == hot else "", LBLUE if i == hot else "white", size=8.5)
            ax.text(x - .15, 7.2 - i * .85, str(i), ha="right", va="center", fontsize=8.5, color=GRAY)
        ax.text(x + 2.1, 3.85, "... up to 1023", ha="center", fontsize=8.5, color=GRAY)
        ax.text(x + 2.1, 3.25, f"at {base}", ha="center", fontsize=8.5, family="monospace")
    table(3.2, "root table", "0x81000000", 1, "next: 0x81001000")
    table(9.6, "second table", "0x81001000", 3, "page: 0x80042000")
    ax.text(0, 6.7, "satp\nregister", va="center", fontsize=9.5); line(ax, [(1.7, 6.7), (2.7, 6.7)])
    line(ax, [(4.2, 9.3), (4.2, 8.55), (2.3, 8.55), (2.3, 6.35), (2.75, 6.35)], BLUE)
    line(ax, [(7.4, 6.35), (8.3, 6.35), (8.3, 7.2), (9.2, 7.2)])
    line(ax, [(12.4, 9.3), (12.4, 8.55), (8.75, 8.55), (8.75, 4.65), (9.15, 4.65)], BLUE)
    ax.text(0, 1.5, "physical\n0x80042A10", va="center", family="monospace", fontsize=9.5)
    box(ax, 6.0, .9, 7.2, 1.2, "page number = 0x80042", LBLUE); box(ax, 13.2, .9, 5.4, 1.2, "offset = 0xA10", LORANGE)
    line(ax, [(13.8, 4.65), (14.5, 4.65), (14.5, 2.7), (9.6, 2.7), (9.6, 2.1)])
    line(ax, [(16.6, 9.3), (16.6, 2.1)], ORANGE, ls="--"); ax.text(16.8, 6, "copied\nunchanged", color=ORANGE, fontsize=9.5, va="center")
    save(fig, "sv32")


STYLE = {"A": (LBLUE, None), "B": (LORANGE, "///"), "C": ("white", "...")}

def schedule():
    from scheduler import JOBS, simulate
    fig, ax = canvas(7.0, 3.0, 17.6, 5.4)
    for r, (label, policy, q) in enumerate([("FCFS", "FCFS", 0), ("SJF", "SJF", 0), ("SRTF", "SRTF", 0), ("RR, slice 2", "RR", 2)]):
        y = 4.1 - r * 1.05
        ax.text(3.2, y + .4, label, ha="right", va="center", weight="bold")
        chart, _, _ = simulate(JOBS, policy, q)
        merged = []
        for job, a, b in chart:
            if merged and merged[-1][0] == job and policy != "RR": merged[-1][2] = b
            else: merged.append([job, a, b])
        for job, a, b in merged:
            fc, hatch = STYLE[job]
            ax.add_patch(Rectangle((3.5 + a, y), b - a, .8, fc=fc, ec=INK if job == "A" else GRAY, hatch=hatch, lw=1.1))
            ax.add_patch(Rectangle((3.5 + a, y), b - a, .8, fc="none", ec=INK, lw=1.2))
            ax.text(3.5 + (a + b) / 2, y + .4, job, ha="center", va="center", weight="bold", bbox=dict(fc="white", ec="none", pad=1.2))
    for t in range(0, 15, 2):
        ax.plot([3.5 + t] * 2, [.8, .9], color=GRAY, lw=1); ax.text(3.5 + t, .4, str(t), ha="center", color=GRAY)
    ax.text(3.2, .4, "time", ha="right", color=GRAY)
    save(fig, "schedule")


def bobbin():
    from run_bobbin import boot
    names = ["spinner", "primes", "rogue"]
    m = boot(names, 300)
    spans, last_mode = [], 3                     # (who, start, end); who -1 = kernel
    start, who, kills = 0, -1, []
    while not m.halted:
        m.step()
        now = (m.pc - 0x80000000 >> 16) - 1 if m.mode == 0 else -1
        if now != who:
            spans.append((who, start, m.mtime)); start, who = m.mtime, now
    spans.append((who, start, m.mtime))
    fig, ax = plt.subplots(figsize=(7.0, 2.7))
    rows = {0: 3, 1: 2, 2: 1, -1: 0}
    look = {0: (BLUE, None), 1: (LORANGE, "////"), 2: (INK, None), -1: (GRAY, None)}
    END = 6000
    for who, a, b in spans:
        if a > END: break
        fc, h = look[who]
        ax.add_patch(Rectangle((a, rows[who] + .12), min(b, END) - a, .76, fc=fc, ec=ORANGE if who == 1 else fc, hatch=h, lw=.6))
    ax.set_xlim(0, END); ax.set_ylim(0, 4)
    ax.set_yticks([.5, 1.5, 2.5, 3.5], ["kernel", "rogue (2)", "primes (1)", "spinner (0)"])
    ax.set_xlabel("time in ticks (one instruction each)")
    k = max(b for w, a, b in spans if w == 2)
    ax.annotate("killed for touching\nkernel memory", (k, 1.5), (k + 500, 1.42), va="center", fontsize=9.5, arrowprops=dict(arrowstyle="-|>", color=INK))
    save(fig, "bobbin")
    kernel = sum(b - a for w, a, b in spans if w == -1)
    print(f"   kernel ticks {kernel} of {m.mtime} = {kernel / m.mtime:.1%}, spans {len(spans)}")


def mountain():
    text = (HERE.parent / "code/c/results_m5max.txt").read_text()
    part = text.split("== latency")[1].split("==")[0]
    pts = [(int(a), float(b)) for a, b in re.findall(r"^\s*(\d+)\s+([\d.]+)$", part, re.M)]
    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    ax.plot(*zip(*pts), color=BLUE, marker="o", ms=5)
    ax.set_xscale("log", base=2); ax.set_yscale("log")
    ticks = [16, 128, 1024, 16384, 262144]
    ax.set_xticks(ticks, ["16 KB", "128 KB", "1 MB", "16 MB", "256 MB"])
    ax.set_yticks([1, 10, 100], ["1", "10", "100"])
    ax.set_xlabel("size of the data being visited"); ax.set_ylabel("nanoseconds per load")
    ax.set_ylim(.5, 300)
    for x, l in ((128, "L1 size (128 KB)"), (16384, "L2 size (16 MB)")):
        ax.axvline(x, color=ORANGE, ls="--", lw=1.4); ax.text(x * .88, 260, l, color=ORANGE, fontsize=9.5, va="top", ha="right")
    ax.grid(axis="y", color="#e2e8f0", lw=.8); ax.set_axisbelow(True)
    save(fig, "mountain")


if __name__ == "__main__":
    for f in (nand, formats, datapath, pipeline, cache, sv32, schedule, bobbin, mountain):
        if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]:
            f()
