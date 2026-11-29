"""Aggregation queries powering the scouting UI."""
from typing import Any, Dict, List
import duckdb
from .champs import ROLES

Con = duckdb.DuckDBPyConnection


def side_tendencies(con: Con, team: str) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for side in ("blue", "red"):
        games = con.execute("SELECT count(DISTINCT game_id) FROM picks WHERE team=? AND side=?", [team, side]).fetchone()[0]
        picks = con.execute("SELECT champion, count(*) c FROM picks WHERE team=? AND side=? GROUP BY 1 ORDER BY c DESC, 1 LIMIT 8", [team, side]).fetchall()
        bans = con.execute("SELECT champion, count(*) c FROM bans WHERE team=? AND side=? GROUP BY 1 ORDER BY c DESC, 1 LIMIT 8", [team, side]).fetchall()
        out[side] = {"games": games,
                     "picks": [{"champion": c, "count": n} for c, n in picks],
                     "bans": [{"champion": c, "count": n} for c, n in bans]}
    return out


def player_pools(con: Con, team: str) -> List[Dict[str, Any]]:
    roles = dict(con.execute("SELECT player, mode(role) FROM picks WHERE team=? GROUP BY 1", [team]).fetchall())
    rows = con.execute(
        "SELECT player, champion, count(*) g, sum(win::INT) w, coalesce(sum(kills),0) k, coalesce(sum(deaths),0) d, coalesce(sum(assists),0) a "
        "FROM picks WHERE team=? GROUP BY 1,2 ORDER BY 1, g DESC, 2", [team]).fetchall()
    pools: Dict[str, Dict[str, Any]] = {p: {"player": p, "role": r, "games": 0, "pool": []} for p, r in roles.items()}
    for p, c, g, w, k, d, a in rows:
        pools[p]["games"] += g
        pools[p]["pool"].append({"champion": c, "games": g, "wins": int(w), "win_rate": round(w / g * 100, 1), "kda": round((k + a) / max(d, 1), 2)})
    best = {}  # substitutes and past players are noise for scouting: keep the player with most games per role
    for pl in pools.values():
        if pl["role"] not in best or pl["games"] > best[pl["role"]]["games"]:
            best[pl["role"]] = pl
    return [best[r] for r in ROLES if r in best]


def fearless_forecast(con: Con, team: str, locked: List[str]) -> List[Dict[str, Any]]:
    locked_champions = set(locked)
    forecasts = []
    for player in player_pools(con, team):
        top_pool = sorted(player["pool"], key=lambda champ: (-champ["games"], champ["champion"]))[:8]
        available = [champ for champ in top_pool if champ["champion"] not in locked_champions]
        available_games = sum(champ["games"] for champ in available)
        available_pct = round(available_games / player["games"] * 100, 1) if player["games"] else 0
        if not available:
            risk = "critical"
        elif available_pct < 40:
            risk = "high"
        elif available_pct < 70:
            risk = "medium"
        else:
            risk = "low"
        forecasts.append({
            "player": player["player"],
            "role": player["role"],
            "champions": available,
            "available_games": available_games,
            "games": player["games"],
            "available_pct": available_pct,
            "risk": risk,
        })
    return forecasts


def macro_context(con: Con, team: str) -> Dict[str, Any]:
    routes = con.execute("SELECT first_route, count(*) c FROM macro WHERE team=? GROUP BY 1 ORDER BY c DESC, 1", [team]).fetchall()
    gv, df, n = con.execute("SELECT avg(voidgrub_first::INT), avg(dragon_first::INT), count(*) FROM macro WHERE team=?", [team]).fetchone()
    wards = con.execute("SELECT cell_x, cell_y, n FROM wards WHERE team=?", [team]).fetchall()
    return {"games": n, "jungle_routes": [{"route": r, "count": c} for r, c in routes],
            "voidgrub_priority": round(gv or 0, 2), "dragon_priority": round(df or 0, 2),
            "ward_heatmap": [{"x": x, "y": y, "n": c} for x, y, c in wards]}


def how_to_win(con: Con, team: str, locked: List[str]) -> List[Dict[str, str]]:
    lk, out = set(locked), []
    for pl in player_pools(con, team):
        gone = [c["champion"] for c in pl["pool"] if c["champion"] in lk]
        rem = [c["champion"] for c in pl["pool"] if c["champion"] not in lk]
        if not gone:
            continue
        sev = "critical" if not rem else "warning" if len(rem) <= 2 else "info"
        tip = "no tracked champions left - expect an off-pool pick, deprioritize bans on them" if not rem else f"target-ban {rem[0]}"
        out.append({"severity": sev, "player": pl["player"], "message": f"{pl['player']} ({pl['role']}) lost {', '.join(gone)}; {len(rem)} left - {tip}."})
    m = macro_context(con, team)
    if m["voidgrub_priority"] >= 0.6:
        out.append({"severity": "info", "player": "team", "message": f"{team} prioritizes Voidgrubs ({int(m['voidgrub_priority'] * 100)}%): draft early lane priority/wave-clear to contest."})
    elif m["dragon_priority"] >= 0.6:
        out.append({"severity": "info", "player": "team", "message": f"{team} prioritizes Dragon ({int(m['dragon_priority'] * 100)}%): draft bot-side prio and a mid-roam to answer."})
    return out
