"""End-to-end loader test on a tiny fake GRID repo (real data must never be committed)."""
import csv
import json
import sys

import duckdb

from app import grid_loader
from app.grid_loader import zstd


def _csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def test_loader_builds_expected_tables(tmp_path, monkeypatch):
    repo, gid = tmp_path / "repo", "g-1"
    _csv(repo / "lol" / "series.csv", [{"series_id": "S1", "event": "E", "stage": "S", "scheduled_start": "x",
                                         "teams": "Alpha vs Beta", "file": "lol/events_S1.jsonl.zst", "ability_supplement": ""}])
    _csv(repo / "meta" / "games.csv", [{"title": "lol", "series_id": "S1", "game_id": gid, "game_number": "1", "map": "SR", "patch": "15.1",
                                         "started_at": "x", "finished": "True", "winner_team_id": "1", "team1_id": "1", "team1_name": "Alpha",
                                         "team1_side": "blue", "team1_score": "10", "team2_id": "2", "team2_name": "Beta", "team2_side": "red",
                                         "team2_score": "3", "session": "1", "session_valid": "True"}])
    rows = []
    for tid, tname, side, champs in (("1", "Alpha", "blue", ["Viego", "Lulu", "Jax", "Jinx", "Azir"]),  # scrambled lane order
                                     ("2", "Beta", "red", ["Ornn", "Vi", "Ahri", "Kaisa", "Rell"])):
        for k, ch in enumerate(champs):
            rows.append({"title": "lol", "series_id": "S1", "game_id": gid, "game_number": "1", "team_id": tid, "team_name": tname, "side": side,
                         "player_id": f"p{tid}{k}", "player_name": f"P{tid}{k} ", "character_id": "c", "character_name": ch,
                         "participation_status": "active", "session": "1"})
    _csv(repo / "meta" / "rosters.csv", rows)

    ss = {"games": [{"id": gid, "teams": [
        {"id": "1", "side": "blue", "players": [{"id": "p10", "kills": 3, "deaths": 1, "killAssistsGiven": 5, "position": {"x": 3000, "y": 9000}}]},
        {"id": "2", "side": "red", "players": [{"id": "p20", "kills": 0, "deaths": 3, "killAssistsGiven": 1}]}],
        "draftActions": [{"type": "ban", "drafter": {"id": "2"}, "draftable": {"name": "Skarner"}}]}]}
    event = {"type": "player-completed-slayVoidGrub", "actor": {"id": "p10", "state": {"teamId": "1"}}, "seriesState": ss}
    with zstd.open(repo / "lol" / "events_S1.jsonl.zst", "wt", encoding="utf-8") as f:
        f.write(json.dumps({"events": [event]}) + "\n")

    db = tmp_path / "out.duckdb"
    monkeypatch.setattr(sys, "argv", ["grid_loader", str(repo), "--db", str(db), "--scope", "Alpha", "--no-ddragon"])
    grid_loader.main()

    c = duckdb.connect(str(db), read_only=True)
    assert c.execute("select count(*) from picks").fetchone()[0] == 10
    roles = dict(c.execute("select champion, role from picks").fetchall())
    assert (roles["Jax"], roles["Viego"], roles["Lulu"]) == ("Top", "Jungle", "Support")
    assert c.execute("select count(*) from picks where player like '% '").fetchone()[0] == 0
    assert c.execute("select kills, deaths, assists from picks where pid='p10'").fetchone() == (3, 1, 5)
    assert c.execute("select team, champion from bans").fetchall() == [("Beta", "Skarner")]
    assert dict(c.execute("select team, voidgrub_first from macro").fetchall()) == {"Alpha": True, "Beta": False}
    assert c.execute("select sum(n) from wards where team='Alpha'").fetchone()[0] == 1
