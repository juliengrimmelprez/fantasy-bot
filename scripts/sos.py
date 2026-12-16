"""Team pace/defensive rating (2026-27) and the December schedule with opponents.
Writes reports/sos.json. Sends nothing."""
import io, json, time
from pathlib import Path
import pandas as pd, requests

HDR = {"User-Agent": "Mozilla/5.0 (research script; low volume)"}
def get(url):
    for _ in range(4):
        r = requests.get(url, headers=HDR, timeout=30)
        if r.status_code == 429: time.sleep(60); continue
        r.raise_for_status(); time.sleep(4)
        r.encoding = "utf-8"
        return r.text.replace("<!--", "").replace("-->", "")
    raise RuntimeError(url)

out = {}
html = get("https://www.basketball-reference.com/leagues/NBA_2027.html")
adv = pd.read_html(io.StringIO(html), attrs={"id": "advanced-team"})[0]
adv.columns = [c[-1] if isinstance(c, tuple) else c for c in adv.columns]
adv = adv.loc[:, ~pd.Index(adv.columns).duplicated()]
out["teams"] = {str(r["Team"]).replace("*", ""): {"pace": float(r["Pace"]), "drtg": float(r["DRtg"]), "ortg": float(r["ORtg"])}
                for _, r in adv.iterrows() if str(r["Team"]) not in ("League Average", "nan")}
try:
    out["league"] = {k: float(adv[adv["Team"] == "League Average"].iloc[0][c]) for k, c in (("pace", "Pace"), ("drtg", "DRtg"))}
except Exception as e:
    print("no league avg row", e)
html = get("https://www.basketball-reference.com/leagues/NBA_2027_games-december.html")
g = pd.read_html(io.StringIO(html), attrs={"id": "schedule"})[0]
g.columns = [str(c) for c in g.columns]
out["games"] = [{"date": str(r["Date"]), "visitor": str(r["Visitor/Neutral"]), "home": str(r["Home/Neutral"])} for _, r in g.iterrows()]
Path("reports/sos.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print(len(out["teams"]), "teams;", len(out["games"]), "games;", out.get("league"))
