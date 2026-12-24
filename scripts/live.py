"""Live per-player points for King Coopa vs current opponent, today's scoring period. Sends nothing."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bot
snap = bot.fetch_league_snapshot(); league = snap["league"]
sp = league.scoringPeriodId
raw = league.espn_request.league_get(params={"view": ["mMatchup", "mMatchupScore", "mRoster", "mBoxscore"], "scoringPeriodId": sp})
names = {t.team_id: t.team_name.strip() for t in league.teams}
me = [t.team_id for t in league.teams if t.team_name.strip() == "King Coopa"][0]
out = {"sp": sp}
for m in raw.get("schedule", []):
    h, a = m.get("home", {}), m.get("away", {})
    if me not in (h.get("teamId"), a.get("teamId")) or not (h.get("rosterForCurrentScoringPeriod") or a.get("rosterForCurrentScoringPeriod")):
        continue
    for side in (h, a):
        tid = side["teamId"]; rows = []
        for e in (side.get("rosterForCurrentScoringPeriod") or {}).get("entries", []):
            pp = e.get("playerPoolEntry", {}); pl = pp.get("player", {})
            st = [s for s in pl.get("stats", []) if s.get("scoringPeriodId") == sp and s.get("statSourceId") == 0]
            rows.append({"name": pl.get("fullName"), "slot": e.get("lineupSlotId"), "pts": pp.get("appliedStatTotal"),
                         "stat": st[0].get("appliedTotal") if st else None, "pro": pl.get("proTeamId"), "inj": pl.get("injuryStatus")})
        out[names[tid]] = {"total": side.get("totalPointsLive") or side.get("totalPoints"), "today": rows}
print("LIVEJSON" + json.dumps(out))
