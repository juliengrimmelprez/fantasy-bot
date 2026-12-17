"""Dump league data for offline analysis: standings, every matchup (played and
to come), and each team's projected points/games for every remaining matchup.
Writes reports/league_export.json. Sends nothing."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import bot  # noqa: E402
import planner  # noqa: E402


def main() -> None:
    now = datetime.now(timezone.utc)
    now_ms = int(now.timestamp() * 1000)
    snap = bot.fetch_league_snapshot()
    league, sched, players = snap["league"], snap["sched"], snap["players"]
    state = {"players": players}
    bot.matchup_periods(league, state, 1, sched)
    weeks_by_matchup = state.get("matchup_periods") or {}

    raw = league.espn_request.league_get(params={"view": ["mMatchup", "mMatchupScore", "mSettings"]})
    settings = raw.get("settings", {}).get("scheduleSettings", {})
    id2name = {t.team_id: t.team_name.strip() for t in league.teams}

    matchups = []
    for m in raw.get("schedule", []):
        h, a = m.get("home", {}), m.get("away", {})

        def pts(sd):
            for k in ("totalPointsLive", "totalPoints"):
                if sd.get(k):
                    return float(sd[k])
            by = sd.get("pointsByScoringPeriod") or {}
            return float(sum(by.values())) if by else 0.0
        matchups.append({
            "period": m.get("matchupPeriodId"), "winner": m.get("winner"),
            "playoff_tier": m.get("playoffTierType"),
            "home": id2name.get(h.get("teamId")), "away": id2name.get(a.get("teamId")),
            "home_pts": pts(h), "away_pts": pts(a),
        })

    cur = snap["matchup"]
    n_reg = snap["n_regular"]
    proj = {}
    for t in league.teams:
        name = t.team_name.strip()
        roster = [p for p in players.values() if (p["fantasy_team"] or "").strip().lower() == name.lower()]
        proj[name] = {}
        for mp in range(cur, n_reg + 1):
            weeks = sorted(int(x) for x in weeks_by_matchup.get(str(mp), []))
            pers = planner.week_days(sched, weeks)
            if not pers:
                continue
            pdates = planner.period_dates(sched, pers)
            rem = [p for p in pers if p >= snap["today"]] if mp == cur else pers
            pts_, g = planner.projected_remaining(roster, rem, sched, pdates, now_ms if mp == cur else None)
            proj[name][mp] = {"proj_pts": pts_, "games": g,
                              "start": str(pdates[pers[0]]), "end": str(pdates[pers[-1]]),
                              "days_left": len(rem)}

    out = {
        "generated": now.isoformat(timespec="seconds"),
        "current_matchup": cur, "today_period": snap["today"], "n_regular": n_reg,
        "playoff_team_count": settings.get("playoffTeamCount") or raw.get("settings", {}).get("scheduleSettings", {}).get("playoffTeamCount"),
        "playoff_seeding_rule": settings.get("playoffSeedingRule"),
        "teams": snap["teams"], "matchups": matchups, "projections": proj,
        "my_team": bot.config.MY_TEAM_NAME,
        "players": players, "sched": sched, "weeks_by_matchup": weeks_by_matchup,
        "now_ms": now_ms,
        "draft": [{"player": pk.playerName, "player_id": pk.playerId, "team": getattr(pk.team, "team_name", str(pk.team)).strip(),
                   "round": pk.round_num, "pick": pk.round_pick, "bid": getattr(pk, "bid_amount", 0),
                   "keeper": getattr(pk, "keeper_status", False)} for pk in (league.draft or [])],
        "owners": {t.team_name.strip(): [" ".join(filter(None, [o.get("firstName"), o.get("lastName")]))
                                          if isinstance(o, dict) else str(o) for o in (getattr(t, "owners", None) or [])]
                   for t in league.teams},
    }
    Path("reports").mkdir(exist_ok=True)
    Path("reports/league_export.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(f"exported: {len(matchups)} matchups, {len(proj)} teams, current matchup {cur}")


if __name__ == "__main__":
    main()
