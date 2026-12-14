"""Broadway Rush Report rows as extra line points (Rachel 2026-12-14: try them as training data, else keep them as a
held-out check).

    .venv\\Scripts\\python -m broadway_rush.model.rushreport

Reads data/raw/rushreport.csv (scrapers/rushreport.py) and writes data/processed/model_line_rushreport.csv with the
same columns as model_line.csv, source "rushreport". The backtest adds them with --extra-line.

Each report row gives two points: "N in line at T" (people = N) and "first person at T1" (people = 0, like a Reddit
"I was first"). Reports say only "Week of <Saturday>", so the day is inferred (checked 2026-12-14 against Reddit
counts for the same show within 30 min of the same clock time, offsets -13..+7 days): weekend reports match best on
that Saturday (median log error 0.24 vs 0.4-1.5 on other days), weekday reports on the Wednesday before (0.31; Thursday
0.41). Sunday reports are the Sunday after. Reports before June 2024 have no inputs (grosses, schedule), so they drop.
"""

import json

import numpy as np
import pandas as pd

from broadway_rush.catalog import match, name_keys
from broadway_rush.model.table import (AT_OPENING_HOURS, MAX_HOURS_BEFORE, PROCESSED, RAW, START, Features,
                                       load_policies, opening_lookup)

OUT = PROCESSED / "model_line_rushreport.csv"
OFFSET = {"weekend": 0, "weekday": -3, "sunday": 1}  # days from the "Week of" Saturday


def report_date(week_of: pd.Timestamp, edition: str):
    if edition not in OFFSET:
        return pd.NaT
    if edition == "sunday" and week_of.weekday() == 6:
        return week_of
    if week_of.weekday() != 5:  # only Saturday-dated reports have a known pattern
        return pd.NaT
    return week_of + pd.Timedelta(days=OFFSET[edition])


def hours(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.str[:2], errors="coerce") + pd.to_numeric(s.str[3:5], errors="coerce") / 60


def points(shows: pd.DataFrame, opening, funnel: dict) -> pd.DataFrame:
    b = pd.read_csv(RAW / "rushreport.csv", parse_dates=["week_of"])
    funnel["report_rows"] = len(b)
    b["date"] = [report_date(w, e) for w, e in zip(b.week_of, b.edition)]
    b = b[b.date.notna() & (b.date >= START)].copy()
    funnel["rows_from_june_2024_with_a_known_day"] = len(b)
    keys, by_id, last = name_keys(shows), {s.show_id: s for s in shows.itertuples()}, shows.last_week.max()
    b["show_id"] = [match(n, d.strftime("%Y-%m-%d"), keys, by_id, last)[0] for n, d in zip(b.show, b.date)]
    b = b[b.show_id.ne("") & b.show_id.ne("-")].copy()
    funnel["rows_matched_to_a_show"] = len(b)
    # Published on the "Week of" Saturday at the earliest, so a backtest month only trains on reports out by then
    b["created"] = b.week_of + pd.Timedelta(hours=12)
    count = b.assign(kind="line_count", clock=hours(b.count_time), raw=b.people, people=b.people)
    first = b[b.first_person.notna()].assign(kind="attempt", clock=hours(b.first_person), raw=1, people=0)
    cols = ["show_id", "date", "created", "kind", "clock", "raw", "people"]
    x = pd.concat([count[cols], first[cols]], ignore_index=True).dropna(subset=["clock"])
    x["source"] = "rushreport"
    x["open_hour"] = [opening(s, d)[d.weekday()] for s, d in zip(x.show_id, x.date)]
    x["clock"] = np.minimum(x.clock, x.open_hour - AT_OPENING_HOURS)  # "29 at 10:00" is a count at opening
    x["hours_before"] = x.open_hour - x.clock
    x = x[(x.hours_before > 0) & (x.hours_before <= MAX_HOURS_BEFORE)]
    funnel["line_points"] = len(x)
    x = x.drop_duplicates(["show_id", "date", "clock", "raw"]).copy()
    x["weight"] = 1 / x.groupby(["show_id", "date"]).show_id.transform("size")
    funnel["show_days"] = int(x.groupby(["show_id", "date"]).ngroups)
    funnel["shows"] = int(x.show_id.nunique())
    return x.sort_values(["date", "show_id", "clock"]).reset_index(drop=True)


def build():
    shows = pd.read_csv(PROCESSED / "shows.csv")
    policies = load_policies(shows)
    funnel: dict = {}
    x = points(shows, opening_lookup(policies), funnel)
    # Same inputs as the Reddit points; "recent line level" still comes from Reddit reports only
    reddit = pd.read_csv(PROCESSED / "model_line.csv", parse_dates=["date", "created"])
    x = Features(shows, reddit, policies).build(x)
    x.to_csv(OUT, index=False)
    print(json.dumps(funnel, indent=2))
    return x


if __name__ == "__main__":
    build()
