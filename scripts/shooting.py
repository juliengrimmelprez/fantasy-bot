"""Season totals for every NBA player, 2023-24 to 2026-27, from
Basketball-Reference. Writes reports/shooting_totals.json. Sends nothing."""

from __future__ import annotations

import io
import json
import time
from pathlib import Path

import pandas as pd
import requests

HDR = {"User-Agent": "Mozilla/5.0 (research script; low volume)"}
SEASONS = [2024, 2025, 2026, 2027]
COLS = ["G", "MP", "FG", "FGA", "3P", "3PA", "2P", "2PA", "FT", "FTA", "TRB", "AST", "STL", "BLK", "TOV", "PTS"]


def get(url: str) -> str:
    for _ in range(4):
        r = requests.get(url, headers=HDR, timeout=30)
        if r.status_code == 429:
            time.sleep(60)
            continue
        r.raise_for_status()
        time.sleep(4)
        return r.text.replace("<!--", "").replace("-->", "")
    raise RuntimeError(url)


out = {}
for y in SEASONS:
    html = get(f"https://www.basketball-reference.com/leagues/NBA_{y}_totals.html")
    t = pd.read_html(io.StringIO(html), attrs={"id": "totals_stats"}, extract_links="body")[0]
    t.columns = [c if isinstance(c, str) else c[-1] for c in t.columns]
    rows = {}
    for _, r in t.iterrows():
        name, href = r["Player"]
        if not href or name == "Player":
            continue
        pid = href.rsplit("/", 1)[-1].replace(".html", "")
        if pid in rows:                       # first row = season total for traded players
            continue
        rec = {"name": name, "team": r.get("Team", r.get("Tm", ("", None)))[0]}
        for c in COLS:
            v = r.get(c)
            v = v[0] if isinstance(v, tuple) else v
            try:
                rec[c] = float(v)
            except (TypeError, ValueError):
                rec[c] = 0.0
        rows[pid] = rec
    out[str(y)] = rows
    print(y, len(rows), "players")

Path("reports").mkdir(exist_ok=True)
Path("reports/shooting_totals.json").write_text(json.dumps(out, ensure_ascii=False))
