"""Broadway Rush Report (broadwayrushreport.com): weekly in-person rush tables, Jan 2024 to Aug 2026.

Each archive PDF is one table: show, "people in line" (count at a clock time), first person's arrival time, rush
price, theater. Reports are titled "Week of M-D-YY" plus Weekday / Weekend / Sunday (some "Rainy Day"). Rachel
found it 2026-12-14 (a friend's tip) and asked to test it as training data. robots.txt allows everything; the
footer says "All Rights Reserved", so only the numbers (facts) are kept and it gets credited on the site.

    .venv\\Scripts\\python -m broadway_rush.scrapers.rushreport            # fetch missing PDFs, write the CSV
    .venv\\Scripts\\python -m broadway_rush.scrapers.rushreport --parse    # rebuild the CSV from the cache only

Writes data/raw/rushreport.csv (one row per show per report) and data/raw/rushreport_reports.csv (one per PDF).
"""

import argparse
import html
import re
import sys
import time
import urllib.parse
from pathlib import Path

import requests

from broadway_rush.http import USER_AGENT

ROOT = Path(__file__).resolve().parents[3]
CACHE = ROOT / "data" / "raw" / "rushreport"
PAGE = "https://broadwayrushreport.com/archive"
LINK_RE = re.compile(r'href="(//img1\.wsimg\.com/[^"]+?\.pdf[^"]*)"')
GAP = 3.0


def fetch() -> int:
    """Download archive PDFs not cached yet. Returns how many were fetched."""
    CACHE.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers["User-Agent"] = USER_AGENT
    page = s.get(PAGE, timeout=60)
    page.raise_for_status()
    links = list(dict.fromkeys(html.unescape(u) for u in LINK_RE.findall(page.text)))
    print(f"{len(links)} archive PDFs listed; index of {write_index(page.text)} titles saved", flush=True)
    new = 0
    for url in links:
        # file id folder + name, so two PDFs with the same name don't collide
        dest = CACHE / file_name(url)
        if dest.exists():
            continue
        time.sleep(GAP)
        r = s.get("https:" + url, timeout=120)
        r.raise_for_status()
        if not r.content.startswith(b"%PDF"):
            print(f"not a PDF, skipped: {name}", file=sys.stderr)
            continue
        dest.write_bytes(r.content)
        new += 1
        print(f"{new:3d} {dest.name} ({len(r.content) / 1e6:.1f} MB)", flush=True)
    return new


INDEX = CACHE / "index.csv"
OUT = ROOT / "data" / "raw" / "rushreport.csv"
OUT_REPORTS = ROOT / "data" / "raw" / "rushreport_reports.csv"
ITEM_RE = re.compile(r'<a[^>]+href="(//img1\.wsimg\.com/[^"]+?\.pdf[^"]*)"[^>]*>(.*?)</a>', re.S)
TITLE_RE = re.compile(r"(\d{1,2})-(\d{1,2})-(\d{2,4})")
ROW_RE = re.compile(
    r"(?P<show>[^$]+?)\s+(?P<n>\d+)\+?\s*(?:people\s*)?at\s*(?P<t>\d{1,2}(?::\s?\d{2})?)\s*(?:[AaPp]\.?\s?[Mm]\.?)?\s+"
    r"(?P<first>\d{1,2}(?::\d{2})?\s*[AaPp]\.?\s?[Mm]\.?|\d{1,2}:\d{2}|-|–|—|N/?A|None)?\s*"
    r"\$?\s?(?P<price>\d{2,3})?\b")
ZIP_RE = re.compile(r"(?:NY|New York),?\s*\d{5}(?:-\d{4})?")


def file_name(url: str) -> str:
    parts = urllib.parse.urlparse(url).path.split("/downloads/")[-1].split("/")
    return re.sub(r"[^\w.\- ()*]", "_", urllib.parse.unquote("_".join(parts)))


def write_index(page_html: str):
    rows = []
    for url, inner in ITEM_RE.findall(page_html):
        text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", inner))).replace("Download", "").strip()
        rows.append({"title": text, "url": "https:" + html.unescape(url), "file": file_name(html.unescape(url))})
    import pandas as pd
    pd.DataFrame(rows).drop_duplicates("file").to_csv(INDEX, index=False)
    return len(rows)


def report_meta(title: str) -> dict:
    m = TITLE_RE.search(title)
    mo, d, y = (int(x) for x in m.groups())
    y = y + 2000 if y < 100 else y
    t = title.lower()
    kind = "sunday" if "sunday" in t else "weekend" if "weekend" in t else "weekday" if "weekday" in t else "unlabeled"
    return {"week_of": f"{y:04d}-{mo:02d}-{d:02d}", "edition": kind, "rainy": int("rain" in t)}


def clock(s: str | None, default_pm: bool = False) -> str | None:
    """'9:45', '7:20AM', '3:00 AM', '12:00am' -> 'HH:MM' (24 h). Line counts are morning times."""
    if not s or s.strip() in {"-", "–", "—", "NA", "N/A", "None"}:
        return None
    m = re.match(r"(\d{1,2})(?::\s?(\d{2}))?\s*([AaPp])?", s.strip())
    h, mi, ap = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").lower()
    if ap == "p" and h < 12:
        h += 12
    if ap == "a" and h == 12:
        h = 0
    return f"{h:02d}:{mi:02d}"


def parse_pdf(path: Path) -> tuple[list[dict], int]:
    """Rows from one report, and how many table lines didn't parse."""
    import pypdf
    text = "\n".join(p.extract_text() or "" for p in pypdf.PdfReader(path).pages)
    text = text.replace("’", "'").replace("�", "'")
    flat = re.sub(r"\s+", " ", text)
    flat = re.split(r"Theatre Address|Address", flat, maxsplit=1)[-1]
    rows, missed = [], 0
    for chunk in ZIP_RE.split(flat):
        chunk = chunk.strip()
        if not chunk or not re.search(r"\d", chunk):
            continue
        m = ROW_RE.search(chunk)
        if not m:
            missed += 1
            continue
        rows.append({
            "show": m.group("show").strip(" *"),
            "people": int(m.group("n")),
            "count_time": clock(m.group("t")),
            "first_person": clock(m.group("first")),
            "price": int(m.group("price")) if m.group("price") else None,
            "rest": chunk[m.end():].strip()[:80],
        })
    return rows, missed


def parse():
    import pandas as pd
    idx = pd.read_csv(INDEX)
    rows, reports = [], []
    for r in idx.itertuples():
        path = CACHE / r.file
        if not path.exists():
            continue
        meta = report_meta(r.title)
        got, missed = parse_pdf(path)
        reports.append({**meta, "title": r.title, "file": r.file, "rows": len(got), "unparsed": missed})
        rows += [{**meta, **g, "file": r.file} for g in got]
    pd.DataFrame(reports).sort_values("week_of").to_csv(OUT_REPORTS, index=False)
    out = pd.DataFrame(rows).sort_values(["week_of", "edition", "show"])
    out.to_csv(OUT, index=False)
    rep = pd.DataFrame(reports)
    print(f"{len(rep)} reports, {len(out)} rows ({rep.week_of.min()} to {rep.week_of.max()}); "
          f"{int(rep.unparsed.sum())} table lines unparsed in {int((rep.unparsed > 0).sum())} reports")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--parse", action="store_true", help="only rebuild the CSV from cached PDFs")
    args = ap.parse_args()
    if not args.parse:
        print(f"fetched {fetch()} new PDFs into {CACHE}")
    parse()


if __name__ == "__main__":
    main()
