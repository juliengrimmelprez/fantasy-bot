"""Scrape every 2026-27 NBA box score so far from Basketball-Reference.
Writes reports/boxscores.json (incremental: keeps games already fetched). Sends nothing."""
from __future__ import annotations
import io, json, re, time
from datetime import date, datetime
from pathlib import Path
import pandas as pd, requests

HDR = {"User-Agent": "Mozilla/5.0 (research script; low volume)"}
OUT = Path("reports/boxscores.json")
def cell(x):
    if isinstance(x, tuple) and len(x) == 2: return x
    return (x, None)
def get(url):
    for i in range(5):
        r = requests.get(url, headers=HDR, timeout=30)
        if r.status_code == 429:
            time.sleep(70); continue
        if r.status_code == 404:
            return None
        r.raise_for_status(); r.encoding = "utf-8"; time.sleep(3.2)
        return r.text.replace("<!--", "").replace("-->", "")
    raise RuntimeError(url)
def parse(gid, html):
    teams = re.findall(r'id="box-([A-Z]{3})-game-basic"', html)
    ff = pd.read_html(io.StringIO(html), attrs={"id": "four_factors"})[0]
    ff.columns = [c[-1] if isinstance(c, tuple) else c for c in ff.columns]
    pace = float(ff["Pace"].iloc[0])
    g = {"date": gid[:8], "home": gid[9:], "teams": teams, "pace": pace, "players": [], "score": {}}
    for t in teams:
        tb = pd.read_html(io.StringIO(html), attrs={"id": f"box-{t}-game-basic"}, extract_links="body")[0]
        tb.columns = [c[-1] if isinstance(c, tuple) else c for c in tb.columns]
        for _, r in tb.iterrows():
            name, link = cell(r.iloc[0])
            if not link or "players" not in str(link): 
                if name == "Team Totals": g["score"][t] = float(cell(r["PTS"])[0])
                continue
            rec = {"pid": link.rsplit("/", 1)[-1].replace(".html", ""), "name": name, "team": t, "opp": [x for x in teams if x != t][0]}
            mp = cell(r["MP"])[0]
            if not mp or ":" not in str(mp): continue
            mm, ss = str(mp).split(":"); rec["MIN"] = int(mm) + int(ss) / 60
            for c in num[1:]:
                try: rec[c] = float(cell(r[c])[0])
                except Exception: rec[c] = 0.0
            g["players"].append(rec)
    return g

data = json.loads(OUT.read_text()) if OUT.exists() else {"games": {}}
links = []
for m in ("october", "november", "december", "january", "february", "march", "april"):
    html = get(f"https://www.basketball-reference.com/leagues/NBA_2027_games-{m}.html")
    if not html: continue
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.S):
        b = re.search(r'href="(/boxscores/(\d{9}[A-Z]{3})\.html)"', row)
        if b: links.append((b.group(2), b.group(1)))
print(len(links), "played games listed;", len(data["games"]), "cached")
num = ["MP","FG","FGA","3P","3PA","FT","FTA","ORB","DRB","TRB","AST","STL","BLK","TOV","PF","PTS"]
n = 0
for gid, href in links:
    if gid in data["games"]: continue
    html = get("https://www.basketball-reference.com" + href)
    if not html: continue
    try:
        g = parse(gid, html)
    except Exception as e:  # noqa: BLE001
        print("skip", gid, repr(e)); continue
    data["games"][gid] = g; n += 1
    if n % 25 == 0:
        OUT.write_text(json.dumps(data)); print(n, "fetched")
OUT.write_text(json.dumps(data)); print("done", len(data["games"]), "games")

