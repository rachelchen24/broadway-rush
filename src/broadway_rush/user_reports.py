"""Review the reports people send through the site's "Report rush availability" form (SPEC 3.10).

    python -m broadway_rush.user_reports                 # list pending reports, save their photos to look at
    python -m broadway_rush.user_reports approve ID ...  # add to data/labels/user_reports.csv
    python -m broadway_rush.user_reports reject ID ...   # delete for good

ID can be just the first few characters. Photos go to data/raw/user_report_photos/ and are deleted at review, here and
online. Both folders are git-ignored. The model reads approved reports next to the Reddit ones: after approving, run
`model.table`, then `sync --predict` (a normal refresh does both).
Needs UPSTASH_REDIS_REST_URL and UPSTASH_REDIS_REST_TOKEN in .env (the same ones Vercel uses).
"""

import argparse
import base64
import csv
import json
import os
import sys
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "labels" / "user_reports.csv"
PHOTOS = ROOT / "data" / "raw" / "user_report_photos"
PENDING = "reports:pending"
COLUMNS = ["id", "submitted_at", "date", "show", "show_id", "performance", "arrived", "ahead", "available", "got",
           "bought", "paid", "sro", "sold_out", "notes", "source"]
SOURCE = "site_form"  # how these rows are marked next to the Reddit ones


def redis(*command):
    url, token = os.getenv("UPSTASH_REDIS_REST_URL"), os.getenv("UPSTASH_REDIS_REST_TOKEN")
    if not url or not token:
        sys.exit("UPSTASH_REDIS_REST_URL / UPSTASH_REDIS_REST_TOKEN are missing from .env")
    r = requests.post(url, headers={"Authorization": f"Bearer {token}"}, json=list(command), timeout=20)
    body = r.json()
    if not r.ok or "error" in body:
        sys.exit(f"Database error: {body.get('error', r.status_code)}")
    return body["result"]


def pending() -> dict[str, dict]:
    flat = redis("HGETALL", PENDING) or []
    rows = {k: json.loads(v) for k, v in zip(flat[::2], flat[1::2])}
    return dict(sorted(rows.items(), key=lambda kv: kv[1]["submitted_at"]))


def show(row: dict):
    said = lambda v: "not given" if v in (None, "") else v
    print(f"\n{row['id'][:8]}  {row['show']}, {row['date']}, {row['performance']}  (sent {row['submitted_at'][:16]} UTC)")
    print(f"  arrived {row['arrived']}, people ahead: {said(row['ahead'])}, got tickets: {row['got']}")
    print(f"  rush tickets available: {said(row['available'])}, sold out: {said(row['sold_out'])}, "
          f"standing room: {said(row['sro'])}")
    print(f"  bought: {said(row['bought'])}, price per ticket: {said(row['paid'])}")
    if row["notes"]:
        print(f"  notes: {row['notes']}")
    if row["photo"]:
        data = redis("GET", f"reports:photo:{row['id']}")
        if data:
            PHOTOS.mkdir(parents=True, exist_ok=True)
            path = PHOTOS / f"{row['id']}.jpg"
            path.write_bytes(base64.b64decode(data))
            print(f"  photo: {path}")
        else:
            print("  photo: expired (kept 30 days)")


def save(row: dict):
    """Append to the CSV, unless it's already there (an approve that was cut off halfway)."""
    new = not OUT.exists()
    if not new:
        with OUT.open(encoding="utf-8-sig", newline="") as f:
            if any(r["id"] == row["id"] for r in csv.DictReader(f)):
                return
    row = {**row, "source": "user_verified"}
    for k in ("show", "show_id", "notes"):  # typed by strangers: stop Excel from running it as a formula
        if str(row[k])[:1] in ("=", "+", "-", "@"):
            row[k] = "'" + row[k]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("a", encoding="utf-8-sig" if new else "utf-8", newline="") as f:
        writer = csv.DictWriter(f, COLUMNS, extrasaction="ignore")
        if new:
            writer.writeheader()
        writer.writerow(row)


def observations(opening) -> pd.DataFrame:
    """Approved reports as rows shaped like data/processed/reports.csv: one for the person's own try, and one for what
    they know about the day's tickets. `opening` is model.table.opening_lookup's function.

    Someone who arrived after the box office opened didn't see the morning line, and "available" may be only what was
    left by then, so for them the line position isn't used and the ticket count is marked "remaining", not the total."""
    if not OUT.exists():
        return pd.DataFrame()
    with OUT.open(encoding="utf-8-sig", newline="") as f:
        saved = list(csv.DictReader(f))
    rows = []
    for x in saved:
        day = pd.Timestamp(x["date"])
        hours, minutes = x["arrived"].split(":")
        early = int(hours) + int(minutes) / 60 < opening(x["show_id"], day)[day.weekday()]
        missed = "sro_only" if x["sro"] == "Yes" else "sold_out_before_me"
        common = {
            "comment_id": f"site-{x['id']}", "source": SOURCE, "show": x["show"], "show_id": x["show_id"],
            "perf_date": x["date"], "perf": {"Matinee": "matinee", "Evening": "evening"}.get(x["performance"], "unknown"),
            "created_et": pd.Timestamp(x["submitted_at"]).tz_convert("America/New_York").isoformat(timespec="seconds"),
            "rush_type": "general", "secondhand": False, "confidence": "high", "at_opening": False,
        }
        rows.append({**common, "obs_index": 0, "kind": "attempt", "arrival_time": x["arrived"],
                     "line_position": int(x["ahead"]) + 1 if x["ahead"] and early else None,
                     "outcome": {"Yes": "got_rush", "Only full price": "full_price_only"}.get(x["got"], missed),
                     "tickets": float(x["bought"]) if x["bought"] else None})
        if x["available"] or x["sold_out"] or x["sro"] in ("Yes", "No"):
            rows.append({**common, "obs_index": 1, "kind": "supply",
                         "stated_count": float(x["available"]) if x["available"] else None,
                         "stated_qual": ("total" if early else "remaining") if x["available"] else None,
                         "sold_out_time": x["sold_out"] or None,
                         "sro_offered": {"Yes": "yes", "No": "no"}.get(x["sro"])})
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description="Review reports sent through the site.")
    parser.add_argument("action", nargs="?", choices=["list", "approve", "reject"], default="list")
    parser.add_argument("ids", nargs="*")
    args = parser.parse_args()
    if args.action != "list" and not args.ids:
        parser.error(f"say which report to {args.action}")
    load_dotenv(ROOT / ".env")
    sys.stdout.reconfigure(encoding="utf-8")
    rows = pending()
    if args.action == "list":
        print(f"{len(rows)} pending report{'' if len(rows) == 1 else 's'}")
        for row in rows.values():
            show(row)
        return
    chosen = []
    for short in args.ids:
        match = [r for i, r in rows.items() if i.startswith(short.lower())]
        if len(match) != 1:
            sys.exit(f"{short}: {'no pending report' if not match else 'more than one report'} starts with that. "
                     "Nothing changed.")
        chosen.append(match[0])
    for row in chosen:
        if args.action == "approve":
            save(row)
        redis("DEL", f"reports:photo:{row['id']}")
        (PHOTOS / f"{row['id']}.jpg").unlink(missing_ok=True)
        redis("HDEL", PENDING, row["id"])
        print(f"{'Approved' if args.action == 'approve' else 'Rejected'}: {row['show']}, {row['date']}")


if __name__ == "__main__":
    main()
