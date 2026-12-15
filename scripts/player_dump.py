"""Dump a player's season game log and career per-season totals from Basketball-Reference.
Usage: PLAYER=/players/w/watsope01 SEASON=2027 python scripts/player_dump.py"""
import io, json, os, sys, time
from pathlib import Path
import pandas as pd, requests
HDR = {"User-Agent": "Mozilla/5.0 (research script; low volume)"}
BASE = "https://www.basketball-reference.com"
jobs = [x.split("|") for x in os.environ.get("PLAYERS", "").split(";") if x] or [(os.environ["PLAYER"], os.environ.get("SEASON", "2027"))]
def get(url):
    r = requests.get(url, headers=HDR, timeout=30); r.raise_for_status(); time.sleep(4)
    return r.text.replace("<!--", "").replace("-->", "")
def tables(html):
    out = []
    for t in pd.read_html(io.StringIO(html)):
        cols, seen = [], {}
        for c in t.columns:
            c = c[-1] if isinstance(c, tuple) else str(c)
            seen[c] = seen.get(c, 0) + 1
            cols.append(c if seen[c] == 1 else f"{c}.{seen[c]-1}")
        t.columns = cols
        out.append(t)
    return out
for path, season in jobs:
  try:
    out = {}
    gl = [t for t in tables(get(f"{BASE}{path}/gamelog/{season}")) if "Date" in t.columns and "FGA" in t.columns]
    out["gamelog"] = json.loads(max(gl, key=len).to_json(orient="records"))
    car = [t for t in tables(get(f"{BASE}{path}.html")) if {"Season", "FGA", "3PA", "FTA"}.issubset(t.columns)]
    out["season_tables"] = [json.loads(t.to_json(orient="records")) for t in car]
    name = path.rsplit("/", 1)[-1]
    Path("reports").mkdir(exist_ok=True)
    Path(f"reports/player_{name}.json").write_text(json.dumps(out, indent=1))
    print("ok", name, len(out["gamelog"]), [len(t) for t in out["season_tables"]])
  except Exception as e:
    print("failed", path, season, repr(e))
