"""Print pack for the physical poster (2026-11-30): one PNG per visual + one PDF with a visual per page.

    .venv\\Scripts\\python presentation\\make_print.py            # charts, diagrams, cards, PDF
    .venv\\Scripts\\python presentation\\make_print.py --pdf-only # rebuild the PDF from the PNGs (e.g. after new screenshots)

Writes presentation/print/NN_name.png (300 dpi) and presentation/print/broadway-rush-poster-visuals.pdf (Letter pages,
one visual each, a small label at the bottom for pasting). Site screenshots (01_app_*.png) and the QR code are made
separately and picked up by the PDF step if present. Data "as of" Nov 25, 2026 (last Reddit refresh). Model results
are the final ones (lean_so2 test months, final_locked locked months). Hand-typed numbers below cite process.md.
"""

import json
import sys
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_visuals as mv  # noqa: E402  (same colors and chart style as the slides and site)

ROOT, PROC = mv.ROOT, mv.PROC
OUT = Path(__file__).resolve().parent / "print"
OUT.mkdir(parents=True, exist_ok=True)
BG, CARD, INK, INK2, MUTED, GRID = mv.BG, mv.CARD, mv.INK, mv.INK2, mv.MUTED, mv.GRID
GOLD, TEAL, PINK = mv.GOLD, mv.TEAL, mv.PINK
DISPLAY, BODY = mv.DISPLAY, mv.BODY
AS_OF = "Data through Nov 25, 2026"
DPI = 300


def save(fig, name):
    fig.savefig(OUT / name, dpi=DPI)
    plt.close(fig)
    print("wrote", OUT / name)


def box(ax, x, y, w, h, color=CARD, edge=None, lw=0, r=0.012):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", facecolor=color,
                                edgecolor=edge or color, linewidth=lw, transform=ax.transAxes, clip_on=False))


def blank(figsize):
    fig = plt.figure(figsize=figsize)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    return fig, ax


# ---------- the existing charts, saved again at print resolution ----------
def existing_charts():
    names = {"1_line_growth.png": "06_how_lines_build.png", "2_line_error_by_month.png": "08_line_error_by_month.png",
             "4_tickets_two_tests.png": "11_ticket_tests.png"}
    orig_save, orig_out = mv.save, mv.OUT

    def save_as(fig, name):
        fig.text(0.97, 0.02, AS_OF, ha="right", fontsize=9.5, color=MUTED)
        fig.savefig(OUT / names[name], dpi=DPI)
        plt.close(fig)
        print("wrote", OUT / names[name])

    mv.save = save_as
    try:
        mv.line_growth()
        mv.line_error_by_month()
        mv.tickets_two_tests()
    finally:
        mv.save, mv.OUT = orig_save, orig_out


# ---------- 00 big numbers ----------
def big_numbers():
    fin = json.loads((PROC / f"backtest_{mv.FINAL}.json").read_text(encoding="utf-8"))["pooled"]
    funnel = json.loads((PROC / "model_funnel.json").read_text(encoding="utf-8"))
    reports = len(pd.read_csv(PROC / "reports_v3.csv", usecols=["comment_id"]))
    spend = pd.read_csv(ROOT / "data" / "interim" / "llm_spend.csv")
    cost_col = next(c for c in spend.columns if "usd" in c.lower() or "cost" in c.lower())
    tiles = [
        (f"{funnel['comments_scanned']:,}", "Reddit comments\nread by an AI", ("#ff4fb3", "#a42cf0"), "#fff"),
        (f"{reports:,}", "rush reports pulled out\nand double-checked", ("#19d3c5", "#3a6ff0"), "#fff"),
        (f"{fin['line_combo']['mae']:.2f} vs {fin['line_lookup']['mae']:.2f}", "people off on months the model\nnever saw (model vs baseline)",
         ("#ffd25a", "#ff8a1f"), "#2a1400"),
        (f"${spend[cost_col].sum():.2f}", "total AI cost\nfor the whole dataset", ("#ff6f91", "#d4145a"), "#fff"),
    ]
    fig, ax = blank((16, 3.4))
    fig.patch.set_facecolor(BG)
    w, gap = 0.2275, 0.02
    for i, (big, small, (a, b), ink) in enumerate(tiles):
        x = 0.02 + i * (w + gap)
        grad = np.linspace(0, 1, 256).reshape(1, -1)
        cmap = matplotlib.colors.LinearSegmentedColormap.from_list("g", [a, b])
        ax.imshow(grad, extent=(x, x + w, 0.08, 0.92), aspect="auto", cmap=cmap, transform=ax.transAxes, zorder=1,
                  clip_path=None)
        ax.text(x + 0.018, 0.62, big, fontfamily=DISPLAY, fontsize=36 if len(big) < 10 else 27, color=ink, va="center",
                transform=ax.transAxes, zorder=2)
        ax.text(x + 0.018, 0.27, small, fontsize=15, color=ink, va="center", linespacing=1.25, transform=ax.transAxes, zorder=2)
    save(fig, "00_big_numbers.png")


# ---------- 03 pipeline ----------
def pipeline():
    funnel = json.loads((PROC / "model_funnel.json").read_text(encoding="utf-8"))
    audit = pd.read_csv(PROC / "label_audit.csv", usecols=["verdict"]).verdict.value_counts()
    steps = [
        ("1", "Collect", PINK, [f"{funnel['comments_scanned']:,} comments", "r/Broadway rush threads", "+ 8 fan subreddits",
                                "Jun 2024 – Nov 2026"]),
        ("2", "AI reader", GOLD, ["Claude Haiku", "comment → typed reports:", "line count, spot in line,", "outcome, tickets"]),
        ("3", "Check", GOLD, ["2nd read, whole thread", f"kept {audit.get('keep', 0):,}", f"fixed {audit.get('fix', 0):,}",
                              f"dropped {audit.get('drop', 0):,}"]),
        ("4", "Clean + join", TEAL, [f"{funnel['date_inside_the_shows_run']:,} dated reports", "+ grosses, schedules,",
                                     "policies, weather, subway,", "Times Square, NYU, TKTS"]),
        ("5", "Two models", TEAL, ["Line: LightGBM", "14 inputs", "Tickets: Bayesian", "neg. binomial (NumPyro)"]),
        ("6", "Tested", PINK, ["month by month,", "past data only", "vs a lookup baseline", "3 months locked"]),
        ("7", "The app", PINK, ["your chance of a ticket", "+ when to get there", "every show, 7 days", "+ live TKTS refresh"]),
    ]
    fig, ax = blank((20, 5.4))
    fig.patch.set_facecolor(BG)
    ax.text(0.015, 0.93, "HOW IT WORKS: FROM REDDIT COMMENTS TO A PREDICTION", fontfamily=DISPLAY, fontsize=21, color=INK, va="top")
    n = len(steps)
    gap, y0, h = 0.017, 0.07, 0.68
    w = (0.97 - (n - 1) * gap) / n
    for i, (num, head, color, lines) in enumerate(steps):
        x = 0.015 + i * (w + gap)
        box(ax, x, y0, w, h, CARD, color, 2.2)
        ax.text(x + 0.022, y0 + h - 0.087, num, ha="center", va="center", fontfamily=DISPLAY, fontsize=14,
                color="#2a1400" if color == GOLD else "#fff",
                bbox=dict(boxstyle="circle,pad=0.35", facecolor=color, edgecolor="none"))
        ax.text(x + 0.042, y0 + h - 0.087, head.upper(), va="center", fontfamily=DISPLAY, fontsize=12.5, color=color)
        for j, line in enumerate(lines):
            ax.text(x + 0.01, y0 + h - 0.2 - j * 0.1, line, fontsize=11.5, color=INK if j == 0 else INK2, va="top",
                    fontweight="bold" if j == 0 else "normal")
        if i < n - 1:
            ax.annotate("", xy=(x + w + gap - 0.002, y0 + h / 2), xytext=(x + w + 0.002, y0 + h / 2),
                        xycoords="axes fraction", arrowprops=dict(arrowstyle="-|>", color=GOLD, lw=2.2, mutation_scale=18))
    save(fig, "03_pipeline.png")


# ---------- 04 cleaning funnel ----------
def cleaning_funnel():
    f = json.loads((PROC / "model_funnel.json").read_text(encoding="utf-8"))
    rows = [
        ("Observations the AI pulled out", f["all_observations"], "from " + f"{f['comments_scanned']:,} comments"),
        ("In-person general rush", f["in_person_general_rush"], "lotteries, digital rush, special events out"),
        ("Matched to a Broadway show", f["mapped_to_a_broadway_show"], "show names mapped to a catalog of 121 productions"),
        ("Not low confidence", f["not_low_confidence"], "the AI's own 'unsure' reports dropped"),
        ("Dated, from June 2024", f["stated_valid_date_from_june_2024"], "performance date known"),
        ("Date fits the comment and the run", f["date_inside_the_shows_run"], "2 days before to 14 after; show was running"),
    ]
    ends = [("Line points: time + people in line", f["line_points_after_dropping_duplicates"],
             f"before opening, duplicates dropped · {f['times_corrected_from_pm_to_am']} pm→am typos fixed"),
            ("Ticket show-days (counts and clues)", f["cutoff_show_days"],
             f"{f['cutoff_stated_count']} stated counts, {f['cutoff_lower_only']} 'at least', {f['cutoff_sold_out_caps']} sold-out caps")]
    fig = plt.figure(figsize=(10, 8.2))
    ax = fig.add_axes([0.04, 0.06, 0.92, 0.74])
    ax.set_axis_off()
    top = rows[0][1]
    allrows = rows + ends
    for i, (label, v, note) in enumerate(allrows):
        y = len(allrows) - i
        end = i >= len(rows)
        color = GOLD if end else (PINK if i == 0 else TEAL)
        if end and i == len(rows):
            ax.plot([0, 1], [y + 0.55, y + 0.55], color=GRID, linewidth=1)
        ax.barh(y, v / top, height=0.62, color=color, alpha=.95, edgecolor=BG, linewidth=2)
        small = v / top < 0.14
        ax.text(v / top + 0.012 if small else 0.012, y + 0.02, f"{v:,}", va="center", fontfamily=DISPLAY, fontsize=15,
                color=INK if small else ("#2a1400" if color == GOLD else "#fff"))
        x = (v / top + 0.13) if small else v / top + 0.015
        ax.text(x, y + 0.13, label, va="center", fontsize=13, color=INK, fontweight="bold")
        ax.text(x, y - 0.2, note, va="center", fontsize=10.5, color=INK2)
    ax.set_xlim(0, 1.5)
    ax.set_ylim(0.4, len(allrows) + 0.6)
    mv.title(fig, "Cleaning: 155K comments to model-ready rows",
             "Every step and what it removed. The model trains only on the gold rows at the bottom.")
    fig.text(0.97, 0.02, AS_OF, ha="right", fontsize=9.5, color=MUTED)
    save(fig, "04_cleaning_funnel.png")


# ---------- 05 one comment -> data ----------
EXAMPLE = {
    "thread": "Broadway Rush Community Reporting Thread · Friday 8/29/25",
    "body": "4th in line for Oh Mary! I arrived at 6:15, I heard the first person say that they arrived at 5:30. "
            "I got two tickets together, partial view, 2nd row left balcony.",
    "id": "nbbup88",
}


def comment_card():
    r = pd.read_csv(PROC / "reports_v3.csv", low_memory=False)
    obs = r[r.comment_id == EXAMPLE["id"]]
    show_cols = {"attempt": ["show", "perf_date", "arrival_time", "line_position", "outcome", "tickets", "confidence"],
                 "line_count": ["show", "perf_date", "time", "count", "count_qual", "confidence"]}
    fig, ax = blank((16, 7.4))
    fig.patch.set_facecolor(BG)
    ax.text(0.02, 0.95, "WHAT THE AI READER DOES WITH ONE COMMENT", fontfamily=DISPLAY, fontsize=21, color=INK, va="top")
    ax.text(0.02, 0.875, "A real comment (no username), and the reports it became. The date comes from the thread title.",
            fontsize=13, color=INK2, va="top")
    # comment
    box(ax, 0.02, 0.47, 0.36, 0.33, "#f7f1ff", PINK, 2.5)
    ax.text(0.04, 0.755, "r/Broadway · " + EXAMPLE["thread"], fontsize=9.6, color="#6c5592", va="top")
    ax.text(0.04, 0.68, "\n".join(textwrap.wrap("“" + EXAMPLE["body"] + "”", 44)), fontsize=14.5, color="#2b1a47", va="top",
            linespacing=1.45)
    ax.annotate("", xy=(0.43, 0.55), xytext=(0.39, 0.55), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="-|>", color=GOLD, lw=3, mutation_scale=26))
    # records
    x0 = 0.44
    for k, (_, o) in enumerate(obs.iterrows()):
        cols = show_cols.get(o.kind, ["show", "perf_date"])
        vals = [(c, o[c]) for c in cols if pd.notna(o.get(c))]
        h = 0.1 + 0.052 * len(vals)
        y = 0.8 - h if k == 0 else 0.8 - h - 0.03 - prev_h
        box(ax, x0 + k * 0.275, 0.8 - h, 0.255, h, CARD, GOLD if o.kind == "attempt" else TEAL, 2)
        ax.text(x0 + k * 0.275 + 0.015, 0.8 - 0.045, f"report {k + 1}: {o.kind.replace('_', ' ')}", fontfamily=DISPLAY,
                fontsize=11.5, color=GOLD if o.kind == "attempt" else TEAL, va="center")
        for j, (c, v) in enumerate(vals):
            v = int(v) if isinstance(v, float) and v.is_integer() else v
            ax.text(x0 + k * 0.275 + 0.015, 0.8 - 0.1 - j * 0.052, f"{c}:", fontsize=11.5, color=INK2, va="center",
                    family="Consolas")
            ax.text(x0 + k * 0.275 + 0.125, 0.8 - 0.1 - j * 0.052, str(v), fontsize=11.5, color=INK, va="center",
                    family="Consolas", fontweight="bold")
        prev_h = h
    # validation strip
    box(ax, 0.02, 0.03, 0.96, 0.3, CARD, GRID, 1)
    ax.text(0.04, 0.3, "TESTED LIKE A MODEL, ON HAND-LABELED COMMENTS IT NEVER SAW", fontfamily=DISPLAY, fontsize=11.5,
            color=INK2, va="top")
    stats = [("94%", "report vs. no report\ncalled right"),
             ("87%", "of real reports found\n(recall)"),
             ("67% → 80%", "precision after one prompt fix\n(it was copying numbers\nfrom parent comments)"),
             ("2 passes", "a second, slower read checks\nevery report with the full thread")]
    for i, (big, small) in enumerate(stats):
        x = 0.04 + i * 0.24
        ax.text(x, 0.2, big, fontfamily=DISPLAY, fontsize=22, color=GOLD, va="center")
        ax.text(x, 0.145, small, fontsize=11, color=INK2, va="top", linespacing=1.25)
    save(fig, "05_comment_to_data.png")


# ---------- 07 busiest heatmap ----------
def heatmap():
    d = json.loads((ROOT / "web" / "data" / "predictions.json").read_text(encoding="utf-8"))
    names = {}
    for day in d["days"].values():
        for e in day:
            names[e["show_id"]] = e["name"]
    shows = pd.read_csv(PROC / "shows.csv")
    id_col = "show_id" if "show_id" in shows.columns else shows.columns[0]
    name_col = next(c for c in ("name", "show", "title") if c in shows.columns)
    for sid, nm in zip(shows[id_col], shows[name_col]):
        names.setdefault(sid, nm)
    grid = {sid: [c["typical"] for c in cells] for sid, cells in d["charts"]["show_days"].items()}
    df = pd.DataFrame(grid, index=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]).T
    df = df[df.notna().sum(axis=1) >= 4]
    df = df.loc[df.mean(axis=1).sort_values(ascending=False).index][:16]
    fig = plt.figure(figsize=(10, 8.4))
    ax = fig.add_axes([0.32, 0.06, 0.6, 0.72])
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("h", ["#4a3473", "#7a3fa0", "#d9488f", "#ff9f43", "#ffd25a"])
    vals = df.to_numpy(dtype=float)
    vmax = np.nanpercentile(vals, 97)
    ax.imshow(np.where(np.isnan(vals), np.nan, vals), cmap=cmap, vmin=0, vmax=vmax, aspect="auto")
    for (i, j), v in np.ndenumerate(vals):
        ax.add_patch(plt.Rectangle((j - .5, i - .5), 1, 1, fill=False, edgecolor=BG, linewidth=2.5))
        txt = "–" if np.isnan(v) else f"{v:.0f}"
        ax.text(j, i, txt, ha="center", va="center", fontsize=11.5, fontweight="bold",
                color=MUTED if np.isnan(v) else ("#2a1400" if v > vmax * .62 else "#fff"))
    ax.set_xticks(range(7), df.columns)
    ax.set_yticks(range(len(df)), [names.get(s, s) for s in df.index])
    ax.tick_params(length=0, labelsize=12)
    ax.xaxis.tick_top()
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    mv.title(fig, "Which shows and days are busiest?",
             "Typical people in line in the 2 hours before the box office opens.\n"
             "Brighter = longer line · – = fewer than 3 mornings reported")
    fig.text(0.97, 0.02, AS_OF, ha="right", fontsize=9.5, color=MUTED)
    save(fig, "07_busiest_heatmap.png")


# ---------- 09 every input tested ----------
GROUP_NAMES = {"weekday": "Day of the week", "recent_reports": "Recent line reports for the show",
               "schedule": "Schedule (2-show days, shows playing)", "grosses": "Box-office grosses",
               "nyu": "NYU calendar", "show_facts": "Show facts (type, seats, weeks running)",
               "times_square": "Times Square foot traffic", "tkts": "TKTS discount board", "stars": "Star casting",
               "holidays_and_events": "Holidays and events", "show_stage": "Previews / days since opening",
               "show_identity": "Which show", "subway_and_season": "Subway riders and tourist season"}
CUT = {"times_square", "tkts", "stars", "holidays_and_events", "show_stage", "subway_and_season"}


def inputs_tested():
    from broadway_rush.model.dropone import report
    r = report()
    r = r[r.group != "none"].sort_values("worse_by")
    fig = plt.figure(figsize=(11, 7.6))
    ax = fig.add_axes([0.36, 0.11, 0.5, 0.66])
    ys = np.arange(len(r))
    colors = [TEAL if g in CUT else GOLD for g in r.group]
    ax.barh(ys, r.worse_by, color=colors, height=.62, edgecolor=BG, linewidth=2)
    ax.set_yticks(ys, [f"{GROUP_NAMES.get(g, g)}  ({n})" for g, n in zip(r.group, r.inputs)])
    ax.axvline(0, color=INK2, linewidth=1)
    ax.set_xlim(r.worse_by.min() - 0.05, r.worse_by.max() + 0.05)
    ax.tick_params(axis="y", length=0, labelsize=11.5)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Change in line error when the group is removed (people)\n← model got better without it · it was helping →")
    for y, (v, m, tt) in enumerate(zip(r.worse_by, r.months_worse, r.t)):
        clear = abs(tt) >= 2
        ax.text(v + (0.004 if v >= 0 else -0.004), y, f"{v:+.3f}" + (" *" if clear else ""), va="center",
                ha="left" if v >= 0 else "right", color=PINK if clear else INK, fontsize=10.5,
                fontweight="bold" if clear else "normal")
        ax.text(r.worse_by.max() + 0.12, y, f"{m}/9", va="center", ha="center", color=INK2, fontsize=10.5,
                transform=ax.transData, clip_on=False)
    ax.text(r.worse_by.max() + 0.12, len(r) - 0.2, "months\nworse", ha="center", va="bottom", color=MUTED, fontsize=9.5,
            clip_on=False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=GOLD, label="Kept (14 inputs)"), Patch(color=TEAL, label="Cut (23 inputs)")],
              loc="lower right", fontsize=10.5)
    mv.title(fig, "37 inputs tested, 14 kept",
             "Each group removed in turn, refit on 9 test months, scored on the identical 1,693 line counts.\n"
             "* = clear effect, bigger than month-to-month noise (|t| ≥ 2). Only day of the week clearly helped;\n"
             "holidays, show stage and subway/season clearly made it worse. Everything else is within noise.")
    save(fig, "09_inputs_tested.png")


# ---------- 10 how the model improved ----------
# Identical test reports throughout (1,693 line counts, 41 stated ticket counts, 9 test months): process.md
# 2026-11-18 03:30 table and 2026-11-23 sold-out entry; locked months from backtest_final_locked.json.
STEPS = [("First model\n(16 inputs)", 4.65, 12.7), ("All 37 inputs", 4.58, 11.8), ("Lean 14 inputs", 4.52, 11.1),
         ("+ sold-out clues\n(final)", 4.52, 9.90)]
LOOKUP_LINE, LOOKUP_TIX = 5.92, 5.16


def model_progress():
    fin = json.loads((PROC / f"backtest_{mv.FINAL}.json").read_text(encoding="utf-8"))["pooled"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(14, 6.4))
    fig.subplots_adjust(left=.06, right=.98, top=.7, bottom=.17, wspace=.22)
    xs = np.arange(len(STEPS))
    for ax, k, ref, head, fmt in ((a, 1, LOOKUP_LINE, "Line: average miss (people)", "{:.2f}"),
                                  (b, 2, LOOKUP_TIX, "Tickets: miss on stated counts", "{:.1f}")):
        vals = [s[k] for s in STEPS]
        ax.bar(xs, vals, color=[GRID, GOLD, GOLD, GOLD][:len(xs)] if k == 1 else [GRID, GOLD, GOLD, GOLD], width=.6,
               edgecolor=BG, linewidth=2)
        ax.axhline(ref, color=TEAL, linewidth=2, linestyle="--")
        ax.text(len(xs) - .5, ref, f"lookup table {fmt.format(ref)}", color=TEAL, fontsize=11, va="bottom", ha="right")
        for x, v in zip(xs, vals):
            ax.text(x, v, fmt.format(v), ha="center", va="bottom", fontfamily=DISPLAY, fontsize=13, color=INK)
        ax.set_xticks(xs, [s[0] for s in STEPS], fontsize=10.5)
        ax.set_ylim(0, max(max(vals), ref) * 1.5)
        ax.set_title(head, loc="left", fontsize=13, color=INK2)
        ax.grid(axis="x", visible=False)
    a.text(0.02, 0.97, f"Locked months, scored once at the end: {fin['line_combo']['mae']:.2f} vs lookup {fin['line_lookup']['mae']:.2f}",
           transform=a.transAxes, fontsize=11.5, color=PINK, fontweight="bold", va="top")
    b.text(0.02, 0.97, "The lookup is still closer on stated counts (people mostly post\nsmall ones), so the site shows its number",
           transform=b.transAxes, fontsize=10.5, color=INK2, va="top")
    mv.title(fig, "Every change tested on the same reports",
             "Each version scored on the identical 9 test months (1,693 line counts, 41 stated ticket counts). The line model\n"
             "beat the lookup table at every step; sold-out clues cut ticket error 11% (better in 7 of 8 months).")
    save(fig, "10_model_improvements.png")


# ---------- 12 the decisions table (features list, printable) ----------
DECISIONS = [
    ("KEPT", GOLD, [
        ("Hours before opening", "when the line count was taken", "the line's shape over the morning; the core input"),
        ("Which show", "a code per show", "removing it scored a bit better but within noise (t = −1.0); kept so each show keeps its own level"),
        ("Day of the week", "Mon–Sun", "the one clear win: +0.13 people worse without it, 7 of 9 months"),
        ("Recent line reports (2)", "the show's typical line lately, + a 'few reports' flag", "+0.06 worse without it, 6 of 9 months"),
        ("Grosses (2)", "% of seats sold and average ticket price last week", "+0.02 worse without; demand signal"),
        ("Schedule (3)", "two shows today, shows playing, rush shows playing", "+0.02 worse without; competition for rushers"),
        ("Show facts (3)", "play or musical, seats, weeks since first report", "within noise alone; helps with NYU + schedule"),
        ("NYU calendar (1)", "classes, finals or break", "within noise alone; with show facts + schedule it gave the best set (4.61)"),
    ]),
    ("CUT", TEAL, [
        ("Subway riders + season (4)", "MTA Midtown riders vs last year, tourist and attendance season", "model better without it: −0.08"),
        ("Previews / days since opening (2)", "from weekly grosses", "−0.05 without; only 2 of 9 months worse"),
        ("Holidays and events (6)", "school breaks, holidays, Thanksgiving, Christmas, Broadway Week, Tonys", "−0.04 without; 1 of 9 months worse"),
        ("Star casting (6)", "stars in cast, their Wikipedia views, final 2 weeks, cast changes", "−0.04 without"),
        ("TKTS board (1)", "share of last 14 days on the discount board", "−0.03 without; the board's history is patchy (archived copies, not daily)"),
        ("Times Square traffic (4)", "pedestrian counts vs last year, hotel occupancy", "−0.02 without"),
        ("Weather (3)", "feels-like temperature, rain, snow at 7–10 am", "best-case test with real weather added nothing (4.73 either way)"),
    ]),
    ("OTHER CHOICES", PINK, [
        ("4 extra ticket inputs", "two-show day, stars, star leaving, TKTS", "no better than the original 4 (11.8 vs 11.1); cut"),
        ("Tickets per person", "1.0, 1.4 or 1.8 tickets each", "1.0 best; more only added error"),
        ("Special days removed", "galas, opening nights, one-off events", "ticket error 15.3 → 11.7"),
        ("Sold-out clues", "'sold out at T' + a line count within 2 h = at most that many tickets", "ticket error −11%, 7 of 8 months better"),
        ("Tree settings", "leaves, minimum data per leaf, L2, learning rate (7 tries)", "all within noise; kept the defaults"),
    ]),
]


def decisions_table():
    def lines(item):
        return max(len(textwrap.wrap(item[1], 40)), len(textwrap.wrap(item[2], 46)))
    need = 0.35 + 0.5 + 0.45 + 0.3 + sum(0.36 + 0.22 + sum(0.2 + 0.16 * lines(i) for i in x[2]) for x in DECISIONS)
    fig, ax = blank((11, need))
    fig.patch.set_facecolor(BG)
    H = fig.get_size_inches()[1]
    y = 1 - 0.35 / H
    ax.text(0.04, y, "EVERY INPUT AND CHOICE WE TESTED", fontfamily=DISPLAY, fontsize=19, color=INK, va="top")
    y -= 0.5 / H
    ax.text(0.04, y, "Line error with all 37 inputs: 4.68 people. Numbers = change when the input is removed (9 test months).",
            fontsize=11, color=INK2, va="top")
    y -= 0.45 / H
    for head, color, items in DECISIONS:
        ax.text(0.04, y, head, fontfamily=DISPLAY, fontsize=13.5, color=color, va="top")
        y -= 0.36 / H
        for name, what, why in items:
            ax.plot([0.04, 0.96], [y + 0.05 / H, y + 0.05 / H], color=GRID, linewidth=.6)
            ax.text(0.04, y - 0.02 / H, name, fontsize=11, color=INK, fontweight="bold", va="top")
            ax.text(0.3, y - 0.02 / H, "\n".join(textwrap.wrap(what, 40)), fontsize=9.8, color=INK2, va="top")
            ax.text(0.62, y - 0.02 / H, "\n".join(textwrap.wrap(why, 46)), fontsize=9.8, color=INK, va="top")
            nlines = max(len(textwrap.wrap(what, 40)), len(textwrap.wrap(why, 46)))
            y -= (0.2 + 0.16 * nlines) / H
        y -= 0.22 / H
    save(fig, "12_decisions_table.png")


# ---------- PDF: one visual per Letter page ----------
LABELS = {"00": "Big numbers (header)", "01": "The app", "02": "QR code to the live site", "03": "How it works (pipeline)",
          "04": "Cleaning funnel", "05": "One comment → data", "06": "How rush lines build", "07": "Busiest shows and days",
          "08": "Proof: line error by month", "09": "37 inputs tested, 14 kept", "10": "Every change tested",
          "11": "Two ticket tests", "12": "Every input and choice (table)"}


def pdf():
    from PIL import Image, ImageDraw, ImageFont
    pages = []
    files = sorted(p for p in OUT.glob("*.png") if p.name[:2].isdigit())
    try:
        font = ImageFont.truetype("segoeui.ttf", 34)
    except OSError:
        font = ImageFont.load_default()
    for f in files:
        im = Image.open(f).convert("RGB")
        landscape = im.width >= im.height
        W, H = (3300, 2550) if landscape else (2550, 3300)  # Letter at 300 dpi
        page = Image.new("RGB", (W, H), "white")
        margin, foot = 150, 110
        scale = min((W - 2 * margin) / im.width, (H - 2 * margin - foot) / im.height, 1.0 if im.width < W else 9)
        im2 = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
        page.paste(im2, ((W - im2.width) // 2, margin + (H - 2 * margin - foot - im2.height) // 2))
        label = f"{f.stem[:2]} · {LABELS.get(f.stem[:2], f.stem)} · printed width {im2.width / 300:.1f} in"
        ImageDraw.Draw(page).text((margin, H - margin - 40), label, fill=(120, 110, 140), font=font)
        pages.append(page)
    out = OUT / "broadway-rush-poster-visuals.pdf"
    pages[0].save(out, save_all=True, append_images=pages[1:], resolution=300)
    print("wrote", out, f"({len(pages)} pages)")


if __name__ == "__main__":
    if "--pdf-only" not in sys.argv:
        big_numbers()
        pipeline()
        cleaning_funnel()
        comment_card()
        existing_charts()
        heatmap()
        inputs_tested()
        model_progress()
        decisions_table()
    pdf()
