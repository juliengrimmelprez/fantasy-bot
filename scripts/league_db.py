"""Build reports/league.db (SQLite) with every team's daily roster and points,
all transactions (waiver, free agent, trade) and the player pool.
Sends nothing."""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from espn_api.basketball import League  # noqa: E402

SLOTS = {0: "PG", 1: "SG", 2: "SF", 3: "PF", 4: "C", 5: "G", 6: "F", 7: "SG/SF", 8: "G/F",
         9: "PF/C", 10: "F/C", 11: "UT", 12: "BE", 13: "IR"}


def main() -> None:
    lg = League(league_id=config.LEAGUE_ID, year=config.SEASON,
                espn_s2=os.environ["ESPN_S2"], swid=os.environ["ESPN_SWID"])
    cur = lg.scoringPeriodId
    teams = {t.team_id: t.team_name.strip() for t in lg.teams}
    db_path = Path("reports/league.db")
    db_path.unlink(missing_ok=True)
    db = sqlite3.connect(db_path)
    db.executescript("""
    CREATE TABLE teams(team_id INTEGER PRIMARY KEY, name TEXT, owners TEXT);
    CREATE TABLE players(player_id INTEGER PRIMARY KEY, name TEXT, nba_team TEXT, positions TEXT,
        fantasy_team TEXT, status TEXT, season_avg REAL, last30 REAL, last15 REAL, games INTEGER);
    CREATE TABLE roster_days(sp INTEGER, team_id INTEGER, player_id INTEGER, slot TEXT,
        started INTEGER, points REAL, played INTEGER, acq_type TEXT);
    CREATE TABLE transactions(tx_id TEXT PRIMARY KEY, type TEXT, status TEXT, sp INTEGER,
        proposed_ms INTEGER, processed_ms INTEGER, team_id INTEGER, bid INTEGER);
    CREATE TABLE tx_items(tx_id TEXT, player_id INTEGER, item_type TEXT, from_team INTEGER, to_team INTEGER);
    CREATE TABLE draft(player_id INTEGER, player TEXT, team_id INTEGER, round INTEGER, pick INTEGER, bid INTEGER);
    """)
    for t in lg.teams:
        owners = ", ".join(" ".join(filter(None, [o.get("firstName"), o.get("lastName")])) if isinstance(o, dict) else str(o)
                           for o in (getattr(t, "owners", None) or []))
        db.execute("INSERT INTO teams VALUES(?,?,?)", (t.team_id, t.team_name.strip(), owners))
    names: dict[int, str] = {}
    seen_tx = set()
    for sp in range(1, cur + 1):
        for attempt in range(3):
            try:
                data = lg.espn_request.league_get(params={"view": ["mRoster", "mTransactions2"], "scoringPeriodId": sp})
                break
            except Exception as e:  # noqa: BLE001
                print("retry", sp, e); time.sleep(3)
        else:
            continue
        for tm in data.get("teams", []):
            for e in tm.get("roster", {}).get("entries", []):
                pl = e.get("playerPoolEntry", {}).get("player", {})
                pid = e.get("playerId"); names[pid] = pl.get("fullName", str(pid))
                pts, played = 0.0, 0
                for s in pl.get("stats", []):
                    if s.get("scoringPeriodId") == sp and s.get("statSourceId") == 0 and s.get("statSplitTypeId") in (5, 0, None):
                        pts = float(s.get("appliedTotal") or 0); played = 1 if s.get("stats") else 0
                slot = SLOTS.get(e.get("lineupSlotId"), str(e.get("lineupSlotId")))
                db.execute("INSERT INTO roster_days VALUES(?,?,?,?,?,?,?,?)",
                           (sp, tm["id"], pid, slot, int(slot not in ("BE", "IR")), pts, played, e.get("acquisitionType")))
        for tx in data.get("transactions", []) or []:
            if tx["id"] in seen_tx:
                continue
            seen_tx.add(tx["id"])
            db.execute("INSERT INTO transactions VALUES(?,?,?,?,?,?,?,?)",
                       (tx["id"], tx.get("type"), tx.get("status"), tx.get("scoringPeriodId", sp),
                        tx.get("proposedDate"), tx.get("processDate"), tx.get("teamId"), tx.get("bidAmount")))
            for it in tx.get("items", []) or []:
                db.execute("INSERT INTO tx_items VALUES(?,?,?,?,?)",
                           (tx["id"], it.get("playerId"), it.get("type"), it.get("fromTeamId"), it.get("toTeamId")))
        if sp % 10 == 0:
            print("sp", sp, "tx so far", len(seen_tx))
    # player pool: everyone rostered today + recent FAs, plus anyone ever rostered or moved
    snap_players = {}
    for t in lg.teams:
        for p in t.roster:
            snap_players[p.playerId] = (p, t.team_name.strip())
    for p in lg.free_agents(size=300):
        snap_players.setdefault(p.playerId, (p, None))
    yr = config.SEASON
    for pid, (p, team) in snap_players.items():
        st = p.stats or {}
        def g(k):
            v = (st.get(k) or {}).get("applied_avg") or 0
            try:
                return float(v)
            except (TypeError, ValueError):
                return 0.0
        try:
            games = int(((st.get(f"{yr}_total") or {}).get("total") or {}).get("GP", 0) or 0)
        except (TypeError, ValueError, AttributeError):
            games = 0
        db.execute("INSERT OR REPLACE INTO players VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (pid, p.name, str(p.proTeam), "/".join(map(str, (getattr(p, "eligibleSlots", None) or [])[:5])),
                    team, (lambda v: ",".join(map(str, v)) if isinstance(v, list) else str(v or ""))(getattr(p, "injuryStatus", "")), round(g(f"{yr}_total"), 1), round(g(f"{yr}_last_30"), 1),
                    round(g(f"{yr}_last_15"), 1), games))
    for pid, n in names.items():
        db.execute("INSERT OR IGNORE INTO players(player_id,name) VALUES(?,?)", (pid, n))
    tx_pids = [r[0] for r in db.execute("SELECT DISTINCT player_id FROM tx_items WHERE player_id NOT IN (SELECT player_id FROM players)")]
    for i in range(0, len(tx_pids), 50):
        try:
            for p in lg.player_info(playerId=tx_pids[i:i + 50]) or []:
                db.execute("INSERT OR IGNORE INTO players(player_id,name,nba_team) VALUES(?,?,?)", (p.playerId, p.name, p.proTeam))
        except Exception as e:  # noqa: BLE001
            print("player_info", e)
    for pk in lg.draft or []:
        db.execute("INSERT INTO draft VALUES(?,?,?,?,?,?)",
                   (pk.playerId, pk.playerName, getattr(pk.team, "team_id", None), pk.round_num, pk.round_pick, getattr(pk, "bid_amount", 0)))
    db.commit()
    for tbl in ("teams", "players", "roster_days", "transactions", "tx_items", "draft"):
        print(tbl, db.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0])
    print("tx types", db.execute("SELECT type,status,COUNT(*) FROM transactions GROUP BY 1,2").fetchall())
    print("item types", db.execute("SELECT item_type,COUNT(*) FROM tx_items GROUP BY 1").fetchall())
    print("acq types", db.execute("SELECT acq_type,COUNT(*) FROM roster_days GROUP BY 1").fetchall())
    print("points check", db.execute("SELECT SUM(points), SUM(played) FROM roster_days").fetchone())


if __name__ == "__main__":
    main()
