"""Print pack for the physical poster (2026-11-30, round 2 after Rachel's feedback).

    .venv\\Scripts\\python presentation\\make_print.py                 # both themes: PNGs + one PDF each
    .venv\\Scripts\\python presentation\\make_print.py --theme light   # one theme only
    .venv\\Scripts\\python presentation\\make_print.py --pdf-only      # rebuild PDFs (e.g. after new screenshots)

Output: presentation/print/<theme>/NN_name.png (300 dpi) and presentation/print/broadway-rush-poster-visuals-<theme>.pdf
(Letter pages, one visual each, with a small label). Site screenshots are shared by both themes:
presentation/print/01_app_show_page.png and 01b_app_home.png (taken separately, headless Chrome at 2.5x).

Design rules from Rachel: big text (each visual prints at about a Letter page or smaller), text pure white on dark
(dark purple on light), little empty space, Poppins (the site's font, SIL Open Font License, presentation/fonts/).
Data "as of" Nov 25, 2026 (last Reddit refresh). Model numbers are final (lean_so2 test months, final_locked locked
months). Hand-typed numbers cite process.md.
"""

import json
import sys
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Patch  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PROC = ROOT / "data" / "processed"
PRINT = HERE / "print"
TAG, FINAL = "lean_so2", "final_locked"
AS_OF = "Data through Nov 25, 2026"
DPI = 300

for f in (HERE / "fonts").glob("Poppins-*.ttf"):
    font_manager.fontManager.addfont(str(f))
FONT = "Poppins"

# "TEAL" is now violet: Rachel 2026-11-30, no blue anywhere (purple, pink, gold, orange)
THEMES = {
    "dark": dict(BG="#3b2862", CARD="#4f3a7e", INK="#ffffff", SUB="#ffffff", GRID="#7d66a8", GOLD="#f5c13a",
                 GOLD_INK="#ffc531", TEAL="#ff6fbf", PINK="#ff5fb8", PURPLE="#c08cff", ORANGE="#ff9a3c", PALE_GOLD="#8a6a3a", ON_GOLD="#2a1400"),
    "light": dict(BG="#ffffff", CARD="#f3edfc", INK="#2b1a47", SUB="#2b1a47", GRID="#d6c9ec", GOLD="#f0b429",
                  GOLD_INK="#f07c1a", TEAL="#e0409f", PINK="#d62d8b", PURPLE="#7b3fe4", ORANGE="#f07c1a", PALE_GOLD="#fbe3a6", ON_GOLD="#2a1400"),
}
C = {}
OUT = PRINT


def theme(name):
    global OUT
    C.clear()
    C.update(THEMES[name])
    OUT = PRINT / name
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "figure.facecolor": C["BG"], "axes.facecolor": C["BG"], "savefig.facecolor": C["BG"],
        "font.family": [FONT, "Segoe UI Symbol", "DejaVu Sans"],  # fallbacks for → and ≥, which Poppins lacks
        "font.size": 16, "text.color": C["INK"], "axes.labelcolor": C["INK"], "xtick.color": C["INK"],
        "ytick.color": C["INK"], "axes.edgecolor": C["GRID"], "axes.grid": True, "grid.color": C["GRID"], "grid.alpha": .55,
        "grid.linewidth": 1, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
        "legend.frameon": False, "legend.labelcolor": C["INK"], "xtick.labelsize": 15, "ytick.labelsize": 15,
        "axes.labelsize": 16,
    })


def save(fig, name):
    fig.savefig(OUT / name, dpi=DPI, bbox_inches="tight", pad_inches=0.18)
    plt.close(fig)
    print("wrote", OUT / name)


def heading(fig, head, sub=None, y=0.985, size=26):
    fig.text(0.0, y, head.upper(), fontsize=size, fontweight="black", color=C["INK"], va="top")
    if sub:
        fig.text(0.0, y - 0.075 * 10 / fig.get_size_inches()[1] * 0.9, sub, fontsize=16, color=C["SUB"], va="top",
                 linespacing=1.25)


def blank(w, h):
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    ax.set_xlim(0, w)  # axes units = inches, so layout is easy to reason about
    ax.set_ylim(0, h)
    return fig, ax


def stack(ax, x, y, lines, size, step, **kw):
    """Draw lines one by one, `step` inches apart (Poppins' built-in line height is too tall for tight boxes)."""
    for i, line in enumerate(lines):
        ax.text(x, y - i * step, line, fontsize=size, va="top", **kw)


def grad_bars(ax, bars, c1, c2, horizontal=False):
    """Paint each bar with a c1 -> c2 gradient (bottom to top, or base to tip when horizontal). Rachel 2026-11-30."""
    xl, yl = ax.get_xlim(), ax.get_ylim()
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("g", [c1, c2])
    for b in bars:
        x, y = b.get_xy()
        w, hgt = b.get_width(), b.get_height()
        g = np.linspace(0, 1, 256).reshape(1, -1) if horizontal else np.linspace(0, 1, 256).reshape(-1, 1)
        im = ax.imshow(g, extent=(x, x + w, y, y + hgt), cmap=cmap, aspect="auto", origin="lower",
                       zorder=b.get_zorder(), interpolation="bicubic")
        im.set_clip_path(b)
        b.set_facecolor("none")
    ax.set_xlim(xl)
    ax.set_ylim(yl)


# Gradient pairs: gold with orange, pink with purple
def gold_pair():
    return C["ORANGE"], C["GOLD"]


def pink_pair():
    return C["PURPLE"], C["TEAL"]


def card(ax, x, y, w, h, fill=None, edge=None, lw=2.5, r=0.12):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", facecolor=fill or C["CARD"],
                                edgecolor=edge or fill or C["CARD"], linewidth=lw, clip_on=False))


def funnel_json():
    return json.loads((PROC / "model_funnel.json").read_text(encoding="utf-8"))


def backtest(tag):
    return json.loads((PROC / f"backtest_{tag}.json").read_text(encoding="utf-8"))


# ---------- 00 big numbers ----------
def big_numbers():
    fin = backtest(FINAL)["pooled"]
    reports = len(pd.read_csv(PROC / "reports_v3.csv", usecols=["comment_id"]))
    spend = pd.read_csv(ROOT / "data" / "interim" / "llm_spend.csv")
    cost = spend[next(c for c in spend.columns if "usd" in c.lower() or "cost" in c.lower())].sum()
    tiles = [(f"{funnel_json()['comments_scanned']:,}", "Reddit comments read by an AI", "#e0409f"),
             (f"{reports:,}", "rush reports pulled out and double-checked", "#7b3fe4"),
             (f"{fin['line_combo']['mae']:.2f} vs {fin['line_lookup']['mae']:.2f}",
              "people off on months the model never saw (model vs baseline)", "#f0b429"),
             (f"${cost:.2f}", "total AI cost for the whole dataset", "#f07c1a")]
    # Four full-width rows, big number left and its label right beside it (Rachel: less white space). This shape
    # fills a landscape Letter page instead of floating in it.
    W, th, gap = 10.5, 1.72, 0.16
    H = 4 * th + 3 * gap
    fig, ax = blank(W, H)
    for i, (big, small, fill) in enumerate(tiles):
        y = H - (i + 1) * th - i * gap
        ink = C["ON_GOLD"] if fill == "#f0b429" else "#ffffff"
        card(ax, 0, y, W, th, fill, r=0.14)
        ax.text(0.3, y + th / 2, big, fontsize=52, fontweight="black", color=ink, va="center")
        wrapped = textwrap.wrap(small, 30)
        stack(ax, 5.35, y + th / 2 + 0.2 * len(wrapped) - 0.03, wrapped, 21, 0.4, fontweight="semibold", color=ink)
    save(fig, "00_big_numbers.png")


# ---------- 03 pipeline (two rows, big text) ----------
def pipeline():
    f = funnel_json()
    audit = pd.read_csv(PROC / "label_audit.csv", usecols=["verdict"]).verdict.value_counts()
    steps = [
        ("Collect", C["PURPLE"], [f"{f['comments_scanned']:,}", "Reddit comments,", "rush threads +", "8 fan subreddits"]),
        ("AI reader", C["PURPLE"], ["Claude Haiku", "turns comments", "into reports: line,", "spot, outcome"]),
        ("Check", C["PINK"], ["2nd full read", f"kept {audit.get('keep', 0):,}", f"fixed {audit.get('fix', 0):,}",
                               f"dropped {audit.get('drop', 0):,}"]),
        ("Clean + join", C["GOLD"], [f"{f['date_inside_the_shows_run']:,} reports", "+ grosses, NYU,", "schedules, subway,",
                                     "weather, TKTS"]),
        ("Two models", C["GOLD"], ["Line: LightGBM", "(14 inputs)", "Tickets: Bayes", "neg. binomial"]),
        ("Tested", C["ORANGE"], ["month by month", "on past data,", "vs a baseline,", "3 months locked"]),
        ("The app", C["ORANGE"], ["your chance", "+ when to go,", "every show,", "next 7 days"]),
    ]
    W, bw, bh, gx, gy = 10.5, 2.42, 2.05, 0.27, 0.38
    H = 0.75 + 2 * bh + gy
    fig, ax = blank(W, H)
    ax.text(0, H, "HOW IT WORKS", fontsize=26, fontweight="black", color=C["INK"], va="top")
    pos = [(i * (bw + gx), H - 0.75 - bh) for i in range(4)] + [(i * (bw + gx) + (bw + gx) / 2, 0) for i in range(3)]
    for i, ((head, color, lines), (x, y)) in enumerate(zip(steps, pos)):
        card(ax, x, y, bw, bh, C["CARD"], color, 3)
        ink = C["GOLD_INK"] if color == C["GOLD"] else color
        ax.text(x + 0.17, y + bh - 0.17, f"{i + 1}", fontsize=19, fontweight="black", color=ink, va="top")
        ax.text(x + 0.52, y + bh - 0.2, head.upper(), fontsize=16, fontweight="black", color=ink, va="top")
        ax.text(x + 0.17, y + bh - 0.68, lines[0], fontsize=15, color=C["INK"], va="top", fontweight="bold")
        stack(ax, x + 0.17, y + bh - 1.0, lines[1:], 14.5, 0.29, color=C["INK"])
    arrow = dict(arrowstyle="-|>", color=C["PINK"], lw=3, mutation_scale=22)
    for i in range(3):
        x, y = pos[i]
        ax.annotate("", xy=(x + bw + gx - 0.02, y + bh / 2), xytext=(x + bw + 0.02, y + bh / 2), arrowprops=arrow)
    x3, y3 = pos[3]
    ax.annotate("", xy=(pos[4][0] + bw / 2, pos[4][1] + bh + 0.02), xytext=(x3 + bw / 2, y3 - 0.02),
                arrowprops=dict(arrow, connectionstyle="angle,angleA=-90,angleB=180,rad=0"))
    for i in (4, 5):
        x, y = pos[i]
        ax.annotate("", xy=(x + bw + gx - 0.02, y + bh / 2), xytext=(x + bw + 0.02, y + bh / 2), arrowprops=arrow)
    save(fig, "03_pipeline.png")


# ---------- 04 cleaning funnel ----------
def cleaning_funnel():
    f = funnel_json()
    rows = [("Observations the AI pulled out", f["all_observations"], f"from {f['comments_scanned']:,} comments", C["PURPLE"]),
            ("In-person general rush", f["in_person_general_rush"], "lotteries, digital rush, special events out", C["TEAL"]),
            ("Matched to a Broadway show", f["mapped_to_a_broadway_show"], "names mapped to 121 productions", C["TEAL"]),
            ("Not low confidence", f["not_low_confidence"], "the AI's own 'unsure' reports dropped", C["TEAL"]),
            ("Dated, from June 2024", f["stated_valid_date_from_june_2024"], "performance date known", C["TEAL"]),
            ("Date fits the comment and run", f["date_inside_the_shows_run"], "2 days before to 14 after", C["TEAL"]),
            ("Line points (time + people)", f["line_points_after_dropping_duplicates"],
             f"duplicates dropped, {f['times_corrected_from_pm_to_am']} pm/am typos fixed", C["GOLD"]),
            ("Ticket show-days", f["cutoff_show_days"],
             f"{f['cutoff_stated_count']} counts, {f['cutoff_lower_only']} 'at least', {f['cutoff_sold_out_caps']} sold-out", C["ORANGE"])]
    fig = plt.figure(figsize=(10.5, 7.6))
    ax = fig.add_axes([0, 0, 1, 0.86])
    ax.set_axis_off()
    top = rows[0][1]
    n = len(rows)
    for i, (label, v, note, color) in enumerate(rows):
        y = n - i - (0.35 if i >= 6 else 0)
        w = v / top * 0.5
        bar = ax.barh(y, w, height=0.78, color=color, edgecolor=C["BG"], linewidth=0)
        ax.set_xlim(0, 1.0)
        ax.set_ylim(0.2, n + 0.5)
        # One sweep down the funnel (Rachel 2026-11-30): purple -> pink -> orange -> gold, every bar left to right,
        # each picking up where the bar above left off
        # Pairs only (Rachel 2026-11-30): cleaning steps purple -> pink, the model rows orange -> gold.
        # Every bar runs the same way, left to right; never pink into orange.
        if i < 6:
            grad_bars(ax, bar, "#7b3fe4", "#ff4fae", horizontal=True)
        else:
            grad_bars(ax, bar, "#ff8a1f", "#ffcf3a", horizontal=True)
        ink = C["ON_GOLD"] if i >= 6 else "#ffffff"
        small = w < 0.12
        ax.text(w + 0.012 if small else 0.012, y, f"{v:,}", va="center", fontsize=19, fontweight="black",
                color=C["INK"] if small else ink)
        x = max(w, 0.12) + 0.02 + (0.06 if small else 0)
        ax.text(x, y + 0.17, label, va="center", fontsize=16, fontweight="bold", color=C["INK"])
        ax.text(x, y - 0.2, note, va="center", fontsize=13.5, color=C["SUB"])
    ax.axhline(n - 5.68, xmin=0, xmax=0.98, color=C["GRID"], linewidth=1.5)
    ax.set_xlim(0, 1.0)
    ax.set_ylim(0.2, n + 0.5)
    fig.text(0, 1.0, "CLEANING: COMMENTS TO MODEL ROWS", fontsize=26, fontweight="black", color=C["INK"], va="top")
    fig.text(0, 0.93, "Each step and what it removed. The model trains on the gold rows.", fontsize=16, color=C["SUB"],
             va="top")
    save(fig, "04_cleaning_funnel.png")


# ---------- 05 one comment -> data ----------
EXAMPLE = {"thread": "r/Broadway rush thread · Friday 8/29/25", "id": "nbbup88",
           "body": "4th in line for Oh Mary! I arrived at 6:15, I heard the first person say that they arrived at 5:30. "
                   "I got two tickets together, partial view, 2nd row left balcony."}


def comment_card():
    r = pd.read_csv(PROC / "reports_v3.csv", low_memory=False)
    obs = r[r.comment_id == EXAMPLE["id"]]
    cols = {"attempt": ["show", "perf_date", "arrival_time", "line_position", "outcome", "tickets"],
            "line_count": ["show", "perf_date", "time", "count", "count_qual"]}
    W = 10.5
    quote = textwrap.wrap("“" + EXAMPLE["body"] + "”", 66)
    qh = 0.72 + 0.34 * len(quote)
    rh = 0.75 + 0.33 * max(len(cols[k]) for k in cols)
    sh = 1.75
    H = 1.0 + qh + 0.55 + rh + 0.3 + sh
    fig, ax = blank(W, H)
    ax.text(0, H, "ONE COMMENT, TWO REPORTS", fontsize=26, fontweight="black", color=C["INK"], va="top")
    ax.text(0, H - 0.55, "A real comment (no username) and the reports the AI made from it.", fontsize=16,
            color=C["SUB"], va="top")
    y = H - 1.0 - qh
    card(ax, 0, y, W, qh, C["CARD"], C["PURPLE"], 3)
    ax.text(0.25, y + qh - 0.18, EXAMPLE["thread"], fontsize=13.5, color=C["PURPLE"], fontweight="semibold", va="top")
    stack(ax, 0.25, y + qh - 0.58, quote, 17, 0.34, color=C["INK"])
    ax.annotate("", xy=(W / 2, y - 0.5), xytext=(W / 2, y - 0.05),
                arrowprops=dict(arrowstyle="-|>", color=C["TEAL"], lw=3.5, mutation_scale=26))
    y -= 0.55 + rh
    bw = (W - 0.3) / 2
    for k, (_, o) in enumerate(obs.iterrows()):
        x = k * (bw + 0.3)
        color = C["TEAL"]  # both reports one color (Rachel 2026-11-30): pink, paired with the purple quote
        card(ax, x, y, bw, rh, C["CARD"], color, 3)
        ax.text(x + 0.25, y + rh - 0.18, f"REPORT {k + 1}: {o.kind.replace('_', ' ').upper()}", fontsize=15,
                fontweight="black", color=C["GOLD_INK"] if color == C["GOLD"] else color, va="top")
        vals = [(c, o[c]) for c in cols.get(o.kind, []) if pd.notna(o.get(c))]
        for j, (c, v) in enumerate(vals):
            v = int(v) if isinstance(v, float) and v.is_integer() else v
            yy = y + rh - 0.68 - j * 0.33
            ax.text(x + 0.25, yy, c.replace("_", " "), fontsize=14.5, color=C["SUB"], va="center")
            ax.text(x + 2.1, yy, str(v), fontsize=14.5, color=C["INK"], va="center", fontweight="bold")
    y -= 0.3 + sh
    card(ax, 0, y, W, sh, C["CARD"], C["GRID"], 1.5)
    ax.text(0.25, y + sh - 0.17, "TESTED LIKE A MODEL ON HAND-LABELED COMMENTS", fontsize=13.5, fontweight="black",
            color=C["INK"], va="top")
    stats = [("94%", ["report vs. not,", "called right"]), ("87%", ["of real reports", "found (recall)"]),
             ("67 to 80%", ["precision after", "one prompt fix"]), ("2 reads", ["every report", "checked twice"])]
    for i, (big, small) in enumerate(stats):
        x = 0.25 + i * 2.6
        ax.text(x, y + sh - 0.5, big, fontsize=24, fontweight="black", color=C["GOLD_INK"], va="top")
        stack(ax, x, y + sh - 1.05, small, 14, 0.27, color=C["INK"])
    save(fig, "05_comment_to_data.png")


# ---------- 07 busiest heatmap ----------
def heatmap():
    d = json.loads((ROOT / "web" / "data" / "predictions.json").read_text(encoding="utf-8"))
    names = {e["show_id"]: e["name"] for day in d["days"].values() for e in day}
    shows = pd.read_csv(PROC / "shows.csv")
    name_col = next(c for c in ("name", "show", "title") if c in shows.columns)
    for sid, nm in zip(shows["show_id"] if "show_id" in shows.columns else shows.iloc[:, 0], shows[name_col]):
        names.setdefault(sid, nm)
    grid = {sid: [c["typical"] for c in cells] for sid, cells in d["charts"]["show_days"].items()}
    df = pd.DataFrame(grid, index=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]).T
    df = df[df.notna().sum(axis=1) >= 4]
    df = df.loc[df.mean(axis=1).sort_values(ascending=False).index][:13]
    fig = plt.figure(figsize=(10.5, 8.2))
    ax = fig.add_axes([0.34, 0.0, 0.66, 0.8])
    # Full lavender -> pink -> orange -> gold scale (Rachel 2026-11-30: keep the heatmap colorful; pairs rule not applied here)
    stops = ["#4a3473", "#7a3fa0", "#d9488f", "#ff9f43", "#ffd25a"] if C["BG"] != "#ffffff" else \
        ["#efe8fb", "#c9b2ef", "#e070b0", "#ff9f43", "#ffcc33"]
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("h", stops)
    vals = df.to_numpy(dtype=float)
    vmax = np.nanpercentile(vals, 97)
    ax.imshow(vals, cmap=cmap, vmin=0, vmax=vmax, aspect="auto")
    for (i, j), v in np.ndenumerate(vals):
        ax.add_patch(plt.Rectangle((j - .5, i - .5), 1, 1, fill=False, edgecolor=C["BG"], linewidth=3))
        dark_text = (not np.isnan(v)) and (v > vmax * .55 or C["BG"] == "#ffffff")
        ax.text(j, i, "–" if np.isnan(v) else f"{v:.0f}", ha="center", va="center", fontsize=17, fontweight="bold",
                color=C["INK"] if np.isnan(v) else ("#2a1400" if dark_text else "#ffffff"))
    ax.set_xticks(range(7), df.columns, fontsize=16, fontweight="bold")
    ax.set_yticks(range(len(df)), [names.get(s, s) for s in df.index], fontsize=15.5)
    ax.tick_params(length=0)
    ax.xaxis.tick_top()
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.text(0, 1.0, "WHICH SHOWS AND DAYS ARE BUSIEST?", fontsize=26, fontweight="black", color=C["INK"], va="top")
    fig.text(0, 0.935, "Typical people in line in the 2 hours before the box office opens.\n"
             "Warmer color = longer line · – = fewer than 3 mornings reported", fontsize=16, color=C["SUB"], va="top")
    save(fig, "07_busiest_heatmap.png")


# ---------- 08 line error by month ----------
def line_error_by_month():
    res, fin = backtest(TAG), backtest(FINAL)
    w = pd.DataFrame([{"month": x["month"], "model": x["line_combo"]["mae"], "lookup": x["line_lookup"]["mae"]}
                      for x in res["windows"] + fin["windows"]])
    months = pd.period_range("2025-11", "2026-10", freq="M").astype(str)
    w = w.set_index("month").reindex(months)
    fig, ax = plt.subplots(figsize=(10.5, 6.6))
    fig.subplots_adjust(left=.07, right=.99, top=.7, bottom=.1)
    xs = np.arange(len(months))
    top = w.max(numeric_only=True).max() * 1.2
    for i, m in enumerate(months):
        if m in res["locked"]:
            ax.axvspan(i - .45, i + .45, color=C["PURPLE"], alpha=.18, linewidth=0)
            ax.text(i, top * .97, "LOCKED", ha="center", va="top", color=C["PURPLE"], fontsize=12, fontweight="black")
    ax.plot(xs, w.lookup, color=C["TEAL"], linewidth=3, linestyle="--", marker="s", markersize=9, label="Lookup table")
    ax.plot(xs, w.model, color=C["GOLD"], linewidth=3.5, marker="o", markersize=10, label="Model")
    ax.set_xticks(xs, [pd.Period(m).strftime("%b\n%y") for m in months])
    ax.set_ylim(0, top)
    ax.set_ylabel("Average miss (people in line)")
    ax.legend(loc="lower left", ncols=2, fontsize=15)
    p, q = res["pooled"], fin["pooled"]
    fig.text(0, 0.99, "THE MODEL BEATS THE BASELINE", fontsize=26, fontweight="black", color=C["INK"], va="top")
    fig.text(0, 0.905, f"Each month is predicted using only earlier months. Test months: {p['line_combo']['mae']:.2f} vs "
             f"{p['line_lookup']['mae']:.2f} people off.\n"
             f"LOCKED = 3 months hidden from every modeling decision, then scored once at the very end\n"
             f"(a true final exam): {q['line_combo']['mae']:.2f} vs {q['line_lookup']['mae']:.2f}, and the model won all 3.",
             fontsize=15.5, color=C["SUB"], va="top", linespacing=1.3)
    save(fig, "08_line_error_by_month.png")


# ---------- 09 every input tested ----------
GROUP_NAMES = {"weekday": "Day of the week", "recent_reports": "Recent line reports", "schedule": "Schedule",
               "grosses": "Box-office grosses", "nyu": "NYU calendar", "show_facts": "Show facts",
               "times_square": "Times Square traffic", "tkts": "TKTS discount board", "stars": "Star casting",
               "holidays_and_events": "Holidays and events", "show_stage": "Previews / since opening",
               "show_identity": "Which show", "subway_and_season": "Subway + tourist season"}
CUT = {"times_square", "tkts", "stars", "holidays_and_events", "show_stage", "subway_and_season"}


def inputs_tested():
    from broadway_rush.model.dropone import report
    r = report()
    r = r[r.group != "none"].sort_values("worse_by")
    fig = plt.figure(figsize=(10.5, 8.4))
    ax = fig.add_axes([0.36, 0.09, 0.47, 0.7])
    ys = np.arange(len(r))
    bars = ax.barh(ys, r.worse_by, color=[C["ORANGE"] if g in CUT else C["GOLD"] for g in r.group], height=.7)  # one pair: gold + orange
    ax.set_xlim(r.worse_by.min() - 0.075, r.worse_by.max() + 0.075)
    ax.set_ylim(-0.6, len(r) - 0.4)
    ax.set_yticks(ys, [f"{GROUP_NAMES.get(g, g)} ({n})" for g, n in zip(r.group, r.inputs)], fontsize=15.5)
    ax.axvline(0, color=C["INK"], linewidth=1.2)
    lo, hi = r.worse_by.min(), r.worse_by.max()
    ax.set_xlim(lo - 0.075, hi + 0.075)
    ax.set_xticks([-0.05, 0, 0.05, 0.1])
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Change in error when removed\n(left: better without it · right: it helped)", fontsize=14)
    for y, (v, m, tt) in enumerate(zip(r.worse_by, r.months_worse, r.t)):
        clear = abs(tt) >= 2
        ax.text(v + (0.004 if v >= 0 else -0.004), y, f"{v:+.3f}" + ("*" if clear else ""), va="center",
                ha="left" if v >= 0 else "right", color=C["INK"], fontsize=14.5,
                fontweight="black" if clear else "medium")
        ax.text(1.04, y, f"{m}/9", va="center", ha="center", color=C["INK"], fontsize=15, transform=ax.get_yaxis_transform())
    ax.text(1.04, len(r) - 0.35, "months\nworse", ha="center", va="bottom", color=C["INK"], fontsize=13,
            transform=ax.get_yaxis_transform(), fontweight="semibold")
    ax.legend(handles=[Patch(color=C["GOLD"], label="Kept (14 inputs)"), Patch(color=C["ORANGE"], label="Cut (23)")],
              loc="center right", fontsize=14, bbox_to_anchor=(1.0, 0.45))
    fig.text(0, 1.0, "37 INPUTS TESTED, 14 KEPT", fontsize=26, fontweight="black", color=C["INK"], va="top")
    fig.text(0, 0.94, "Each group removed in turn, refit on 9 test months, same 1,693 line counts.\n"
             "* = clear effect, bigger than month-to-month noise (|t| of 2 or more).", fontsize=16, color=C["SUB"], va="top",
             linespacing=1.3)
    save(fig, "09_inputs_tested.png")


# ---------- 10 how the model improved ----------
# Identical test reports (1,693 line counts, 41 stated ticket counts, 9 test months): process.md 2026-11-18 03:30 table
# and the 2026-11-23 sold-out entry.
STEPS = [("First\nmodel", 4.65, 12.7), ("All 37\ninputs", 4.58, 11.8), ("Lean 14\ninputs", 4.52, 11.1),
         ("+ sold-out\nclues", 4.52, 9.90)]
LOOKUP_LINE, LOOKUP_TIX = 5.92, 5.16


def model_progress():
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 6.2))
    fig.subplots_adjust(left=.06, right=.99, top=.6, bottom=.14, wspace=.2)
    xs = np.arange(len(STEPS))
    for ax, k, ref, head, fmt in ((a, 1, LOOKUP_LINE, "Line: avg miss (people)", "{:.2f}"),
                                  (b, 2, LOOKUP_TIX, "Tickets: miss on stated counts", "{:.1f}")):
        vals = [s[k] for s in STEPS]
        bars = ax.bar(xs, vals, color=[C["PALE_GOLD"]] + [C["GOLD"]] * 3, width=.68)  # one pair: gold + orange
        ax.set_ylim(0, max(max(vals), ref) * 1.22)
        ax.set_xlim(-0.6, len(STEPS) - 0.4)
        ax.axhline(ref, color=C["ORANGE"], linewidth=3, linestyle="--")
        ax.text(0, 1.02, f"dashed = lookup table, {fmt.format(ref)}", transform=ax.transAxes, color=C["ORANGE"],
                fontsize=14, va="bottom", fontweight="bold")
        for x, v in zip(xs, vals):
            ax.text(x, v, fmt.format(v), ha="center", va="bottom", fontsize=16, fontweight="black", color=C["INK"])
        ax.set_xticks(xs, [s[0] for s in STEPS], fontsize=13.5)
        ax.set_ylim(0, max(max(vals), ref) * 1.22)
        ax.set_title(head, loc="left", fontsize=16, fontweight="bold", color=C["INK"], pad=30)
        ax.grid(axis="x", visible=False)
    fig.text(0, 1.0, "EVERY CHANGE TESTED", fontsize=26, fontweight="black", color=C["INK"], va="top")
    fig.text(0, 0.915, "Same test reports for every version. Line: the model beat the lookup table at every step, so\n"
             "the site uses the MODEL for the line. Tickets: the lookup table stayed closer, so the site\n"
             "uses the LOOKUP TABLE for the ticket count.", fontsize=15.5, color=C["SUB"], va="top", linespacing=1.3)
    save(fig, "10_model_improvements.png")


# ---------- 11 two ticket tests: one each wins ----------
def ticket_scores(tag):
    pooled = backtest(tag)["pooled"]
    t = pd.read_csv(PROC / f"backtest_{tag}_tickets.csv")
    lo = t[t.exact.isna() & t.lower_t.notna()]
    return (pooled["tickets_combo"]["mae"], pooled["tickets_lookup"]["mae"], pooled["tickets_combo"]["days"],
            (lo.combo_med >= lo.lower_t).mean() * 100, (lo.lookup_med >= lo.lower_t).mean() * 100, len(lo))


def ticket_tests():
    dev, fin = ticket_scores(TAG), ticket_scores(FINAL)
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 6.6))
    fig.subplots_adjust(left=.02, right=.99, top=.6, bottom=.15, wspace=.12)
    groups = ["9 test\nmonths", "3 locked\nmonths"]
    xs = np.arange(2)
    panels = ((a, (dev[1], fin[1]), (dev[0], fin[0]), "LOOKUP TABLE WINS", "Tickets off on stated counts\n(lower is better)",
               "{:.1f}"),
              (b, (dev[4], fin[4]), (dev[3], fin[3]), "MODEL WINS", "Estimate at least N when someone\ngot ticket #N (higher is better)",
               "{:.0f}%"))
    for ax, lookup, model, head, sub, fmt in panels:
        mb = ax.bar(xs - 0.2, model, width=0.38, color=C["GOLD"], label="Model")
        lb = ax.bar(xs + 0.2, lookup, width=0.38, color=C["TEAL"], label="Lookup table")
        ax.set_ylim(0, max(max(lookup), max(model)) * 1.2)
        ax.set_xlim(-0.6, 1.6)
        grad_bars(ax, mb, *gold_pair())
        grad_bars(ax, lb, *pink_pair())
        for x, v in zip(xs - 0.2, model):
            ax.text(x, v, fmt.format(v), ha="center", va="bottom", fontsize=17, fontweight="black", color=C["INK"])
        for x, v in zip(xs + 0.2, lookup):
            ax.text(x, v, fmt.format(v), ha="center", va="bottom", fontsize=17, fontweight="black", color=C["INK"])
        ax.set_xticks(xs, groups, fontsize=15)
        ax.set_yticks([])
        ax.grid(False)
        ax.set_ylim(0, max(max(lookup), max(model)) * 1.2)
        winner = C["TEAL"] if head.startswith("LOOKUP") else C["GOLD_INK"]
        ax.text(0, 1.22, head, transform=ax.transAxes, fontsize=19, fontweight="black", color=winner, va="bottom")
        ax.text(0, 1.03, sub, transform=ax.transAxes, fontsize=14.5, color=C["INK"], va="bottom", linespacing=1.1)
    fig.legend(handles=[Patch(color=C["GOLD"], label="Model"), Patch(color=C["TEAL"], label="Lookup table")],
               loc="upper center", ncols=2, fontsize=15, bbox_to_anchor=(0.5, 0.03))
    fig.text(0, 1.0, "TWO TICKET TESTS, TWO WINNERS", fontsize=26, fontweight="black", color=C["INK"], va="top")
    fig.text(0, 0.92, "Each method won one test, so the site uses each where it's better: the LOOKUP TABLE gives\n"
             "the ticket count (left); the MODEL gives your chance of a ticket and the line (right).", fontsize=15.5,
             color=C["SUB"], va="top", linespacing=1.3)
    save(fig, "11_ticket_tests.png")


# ---------- 12 the decisions table ----------
DECISIONS = [  # (input, what it is, the number, what it means)
    ("KEPT", "GOLD_INK", [
        ("Hours before opening", "when the count was taken", "core", "the shape of the morning"),
        ("Which show", "a code per show", "t = −1.0", "within noise; keeps each show's level"),
        ("Day of the week", "Mon–Sun", "+0.13", "the one clear win, 7 of 9 months"),
        ("Recent reports (2)", "the show's line lately + few-reports flag", "+0.06", "worse without, 6 of 9 months"),
        ("Grosses (2)", "% seats sold, average ticket price", "+0.02", "worse without; demand signal"),
        ("Schedule (3)", "2-show day, shows playing, rush shows", "+0.02", "worse without; competition"),
        ("Show facts (3)", "play/musical, seats, weeks running", "0.00", "within noise; part of the best set"),
        ("NYU calendar (1)", "classes, finals or break", "4.61", "best set's error, with it in"),
    ]),
    ("CUT", "TEAL", [
        ("Subway + season (4)", "MTA riders, tourist season", "−0.08", "clearly worse with it (t = −2.3)"),
        ("Previews / opening (2)", "stage of the run", "−0.05", "clearly worse with it (t = −3.4)"),
        ("Holidays, events (6)", "breaks, holidays, Tonys, Broadway Week", "−0.04", "clearly worse with it (t = −2.5)"),
        ("Star casting (6)", "stars, Wikipedia views, leaving", "−0.04", "better without; within noise"),
        ("TKTS board (1)", "days on the discount board", "−0.03", "better without; patchy history"),
        ("Times Square (4)", "foot traffic, hotel occupancy", "−0.02", "better without; within noise"),
        ("Weather (3)", "temperature, rain, snow 7–10 am", "4.73", "same error with or without it"),
    ]),
    ("OTHER CHOICES", "PURPLE", [
        ("Extra ticket inputs (4)", "2-show day, stars, TKTS", "11.8", "vs 11.1 without: no better, cut"),
        ("Tickets per person", "1.0, 1.4 or 1.8", "1.0", "best; more only added error"),
        ("Special days", "galas, opening nights", "−23%", "ticket error 15.3 to 11.7"),
        ("Sold-out clues", "sold out at T + a line count", "−11%", "ticket error, 7 of 8 months"),
        ("Tree settings (7 tries)", "leaves, min data, L2, rate", "±0.02", "all within noise; kept defaults"),
    ]),
]


def decisions_table():
    cw = [2.7, 2.95, 1.15, 3.7]  # column widths (in)
    wraps = [23, 25, 10, 33]
    W = sum(cw)
    row_h = []
    for _, _, items in DECISIONS:
        for it in items:
            n = max(len(textwrap.wrap(t, w)) for t, w in zip(it, wraps))
            row_h.append(0.16 + 0.26 * n)
    H = 1.0 + len(DECISIONS) * 0.62 + sum(row_h)
    fig, ax = blank(W, H)
    ax.text(0, H, "EVERY INPUT AND CHOICE WE TESTED", fontsize=23, fontweight="black", color=C["INK"], va="top")
    ax.text(0, H - 0.5, "Numbers = change in line error when the input is removed (all 37: 4.68 people).", fontsize=13.5,
            color=C["SUB"], va="top")
    y = H - 1.0
    k = 0
    for head, color, items in DECISIONS:
        y -= 0.12
        ax.text(0, y, head, fontsize=17, fontweight="black", color=C[color], va="top")
        y -= 0.5
        for it in items:
            h = row_h[k]
            k += 1
            ax.plot([0, W], [y + 0.04, y + 0.04], color=C["GRID"], linewidth=1)
            x = 0
            for j, (t, w) in enumerate(zip(it, wraps)):
                if j == 2:  # the number: big, bold, in the section's color
                    ax.text(x, y - 0.03, t, fontsize=15.5, fontweight="black", color=C[color], va="top")
                else:
                    stack(ax, x, y - 0.06, textwrap.wrap(t, w), 13.5, 0.26, color=C["INK"],
                          fontweight="bold" if j == 0 else ("medium" if j == 3 else "normal"))
                x += cw[j]
            y -= h
    save(fig, "12_decisions_table.png")


# ---------- PDF: one visual per Letter page ----------
LABELS = {"00": "Big numbers", "01": "The app", "02": "QR code to the live site", "03": "How it works",
          "04": "Cleaning funnel", "05": "One comment → data", "07": "Busiest shows and days",
          "08": "Proof: line error by month", "09": "37 inputs tested, 14 kept", "10": "Every change tested",
          "11": "Two ticket tests", "12": "Every input and choice"}


def pdf(name):
    from PIL import Image, ImageDraw, ImageFont
    files = sorted(list((PRINT / name).glob("[0-9][0-9]_*.png")) + list(PRINT.glob("01*_app_*.png")),
                   key=lambda p: p.name.replace("_", "0", 2))
    font = ImageFont.truetype(str(HERE / "fonts" / "Poppins-Medium.ttf"), 34)
    pages = []
    for f in files:
        im = Image.open(f).convert("RGB")
        land = im.width >= im.height
        W, H = (3300, 2550) if land else (2550, 3300)  # Letter at 300 dpi
        page = Image.new("RGB", (W, H), "white")
        m, foot = 120, 90
        s = min((W - 2 * m) / im.width, (H - 2 * m - foot) / im.height)
        im2 = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
        page.paste(im2, ((W - im2.width) // 2, m + (H - 2 * m - foot - im2.height) // 2))
        label = f"{f.stem[:2]} · {LABELS.get(f.stem[:2], f.stem)} · {im2.width / 300:.1f} × {im2.height / 300:.1f} in"
        ImageDraw.Draw(page).text((m, H - m - 40), label, fill=(110, 100, 130), font=font)
        pages.append(page)
    out = PRINT / f"broadway-rush-poster-visuals-{name}.pdf"
    pages[0].save(out, save_all=True, append_images=pages[1:], resolution=300)
    print("wrote", out, f"({len(pages)} pages)")


if __name__ == "__main__":
    names = [sys.argv[sys.argv.index("--theme") + 1]] if "--theme" in sys.argv else ["dark", "light"]
    for nm in names:
        theme(nm)
        if "--pdf-only" not in sys.argv:
            for fn in (big_numbers, pipeline, cleaning_funnel, comment_card, heatmap, line_error_by_month, inputs_tested,
                       model_progress, ticket_tests, decisions_table):
                fn()
        pdf(nm)
