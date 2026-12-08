"""Top-5 draft picks: rookie-season fantasy points per game, first half vs
second half. Scoring = this league's (H2H points, ESPN standard).

Source: Basketball-Reference draft pages and player game logs.
Writes reports/rookies.json and reports/rookies.md. Sends nothing.
"""

from __future__ import annotations

import io
import json
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

DRAFTS = list(range(2018, 2026))     # rookie seasons 2018-19 ... 2025-26
TOP = 5
SPLIT_MONTH_DAY = (2, 1)              # Feb 1 ~ the fantasy regular season's end
HDR = {"User-Agent": "Mozilla/5.0 (research script; low volume)"}
BASE = "https://www.basketball-reference.com"


def get(url: str) -> str:
    for attempt in range(4):
        r = requests.get(url, headers=HDR, timeout=30)
        if r.status_code == 429:
            time.sleep(60)
            continue
        r.raise_for_status()
        time.sleep(4)                 # stay under the site's rate limit
        return r.text.replace("<!--", "").replace("-->", "")
    raise RuntimeError(f"rate limited: {url}")


def top_picks(year: int) -> list[tuple[int, str, str]]:
    html = get(f"{BASE}/draft/NBA_{year}.html")
    i = html.find('data-stat="pick_overall"', html.find("<tbody"))
    print(f"draft page {year}: snippet: {html[max(i-200,0):i+600]!r}")
    rows = re.findall(r'<tr[^>]*>(.*?)</tr>', html, re.S)
    out = []
    for row in rows:
        pk = re.search(r'data-stat="pick_overall"[^>]*>(?:<a[^>]*>)?(\d+)', row)
        pl = re.search(r'data-stat="player"[^>]*>.*?href="(/players/[a-z]/[a-z0-9]+)\.html">([^<]+)<', row, re.S)
        if pk and pl and int(pk.group(1)) <= TOP:
            out.append((int(pk.group(1)), pl.group(2), pl.group(1)))
    return sorted(set(out))[:TOP]


def fp(df: pd.DataFrame) -> pd.Series:
    n = lambda c: pd.to_numeric(df[c], errors="coerce").fillna(0)
    return (2 * n("FG") - n("FGA") + n("FT") - n("FTA") + n("3P") + n("TRB")
            + 2 * n("AST") + 4 * n("STL") + 4 * n("BLK") - 2 * n("TOV") + n("PTS"))


def gamelog(path: str, season: int) -> pd.DataFrame:
    html = get(f"{BASE}{path}/gamelog/{season}")
    tables = pd.read_html(io.StringIO(html))
    for t in tables:
        cols = [c if isinstance(c, str) else c[-1] for c in t.columns]
        t.columns = cols
        if {"Date", "FG", "FGA", "TRB", "AST", "PTS"}.issubset(cols) and len(t) > 5:
            t = t[pd.to_numeric(t["PTS"], errors="coerce").notna()].copy()
            t["Date"] = pd.to_datetime(t["Date"], errors="coerce")
            t = t[t["Date"].notna()]
            mp = t["MP"].astype(str)
            t["MIN"] = mp.map(lambda s: int(s.split(":")[0]) + int(s.split(":")[1]) / 60 if ":" in s else pd.to_numeric(s, errors="coerce"))
            t["FPTS"] = fp(t)
            return t[["Date", "MIN", "FPTS"]]
    raise RuntimeError(f"no game log table: {path} {season}")


def jerome() -> None:
    """Ty Jerome 2026-27: per-game basic + advanced logs and opponent defensive ratings."""
    out = {}
    for kind in ("gamelog", "gamelog-advanced"):
        html = get(f"{BASE}/players/j/jeromty01/{kind}/2027")
        best = None
        for t in pd.read_html(io.StringIO(html)):
            t.columns = [c if isinstance(c, str) else c[-1] for c in t.columns]
            if "Date" in t.columns and len(t) > 5 and (best is None or len(t.columns) > len(best.columns)):
                best = t
        best = best[pd.to_datetime(best["Date"], errors="coerce").notna()]
        out[kind] = json.loads(best.to_json(orient="records"))
    html = get(f"{BASE}/leagues/NBA_2027_ratings.html")
    for t in pd.read_html(io.StringIO(html)):
        t.columns = [c if isinstance(c, str) else c[-1] for c in t.columns]
        if "DRtg" in t.columns:
            out["ratings"] = json.loads(t.to_json(orient="records"))
            break
    Path("reports/jerome.json").write_text(json.dumps(out, indent=1))
    print("jerome:", {k: len(v) for k, v in out.items()})


def main() -> None:
    try:
        jerome()
    except Exception as e:
        print(f"jerome failed: {e!r}")
    rows = []
    for year in DRAFTS:
        season = year + 1
        try:
            picks = top_picks(year)
        except Exception as e:
            print(f"draft {year} failed: {e!r}")
            continue
        print(f"draft {year}: {picks}")
        split = pd.Timestamp(season, *SPLIT_MONTH_DAY)
        for pick, name, path in picks:
            try:
                g = gamelog(path, season)
            except Exception as e:
                print(f"{name} {season}: {e!r}")
                rows.append({"draft": year, "pick": pick, "name": name, "error": str(e)[:120]})
                continue
            a, b = g[g["Date"] < split], g[g["Date"] >= split]
            n = len(g) // 2
            h1, h2 = g.iloc[:n], g.iloc[n:]
            rows.append({
                "draft": year, "pick": pick, "name": name, "games": len(g),
                "pre_g": len(a), "pre_fp": round(a["FPTS"].mean(), 1) if len(a) else None,
                "pre_min": round(a["MIN"].mean(), 1) if len(a) else None,
                "post_g": len(b), "post_fp": round(b["FPTS"].mean(), 1) if len(b) else None,
                "post_min": round(b["MIN"].mean(), 1) if len(b) else None,
                "h1_fp": round(h1["FPTS"].mean(), 1) if len(h1) else None,
                "h2_fp": round(h2["FPTS"].mean(), 1) if len(h2) else None,
                "last20_fp": round(g.tail(20)["FPTS"].mean(), 1),
            })
            print(rows[-1])
    Path("reports").mkdir(exist_ok=True)
    Path("reports/rookies.json").write_text(json.dumps(rows, indent=1))
    print(f"done: {len(rows)} players")


if __name__ == "__main__":
    sys.exit(main())
