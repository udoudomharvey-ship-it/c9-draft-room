"""End-to-end loader test on a tiny fake GRID repo (real data must never be committed)."""
import csv
import json
import sys

import duckdb
import pytest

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


def test_loader_preserves_existing_database_when_feed_parsing_fails(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    _csv(repo / "lol" / "series.csv", [{"series_id": "S1", "teams": "Alpha vs Beta", "file": "lol/feed.zst"}])
    _csv(repo / "meta" / "games.csv", [{"title": "lol", "game_id": "g-1", "series_id": "S1", "game_number": "1",
                                         "winner_team_id": "1", "session_valid": "True", "team1_id": "1", "team1_name": "Alpha",
                                         "team1_side": "blue", "team2_id": "2", "team2_name": "Beta"}])
    rosters = [{"title": "lol", "participation_status": "active", "game_id": "g-1", "team_id": "1", "side": "blue",
                "player_name": f"P{i}", "character_name": champion, "player_id": f"p{i}"}
               for i, champion in enumerate(("Viego", "Lulu", "Jax", "Jinx", "Azir"))]
    _csv(repo / "meta" / "rosters.csv", rosters)
    (repo / "lol" / "feed.zst").touch()

    db = tmp_path / "out.duckdb"
    con = duckdb.connect(str(db))
    con.execute("CREATE TABLE preserved(value VARCHAR)")
    con.execute("INSERT INTO preserved VALUES ('original')")
    con.close()
    monkeypatch.setattr(sys, "argv", ["grid_loader", str(repo), "--db", str(db), "--scope", "Alpha", "--no-ddragon"])

    def fail_parse(_path):
        raise RuntimeError("feed parse failed")

    monkeypatch.setattr(grid_loader, "parse_feed", fail_parse)
    with pytest.raises(RuntimeError, match="feed parse failed"):
        grid_loader.main()

    con = duckdb.connect(str(db), read_only=True)
    assert con.execute("SELECT value FROM preserved").fetchone() == ("original",)
    con.close()
    assert list(tmp_path.glob(".out.duckdb.*.tmp")) == []


def test_loader_adds_unpicked_data_dragon_champions(tmp_path, monkeypatch):
    repo, gid = tmp_path / "repo", "g-1"
    _csv(repo / "lol" / "series.csv", [{"series_id": "S1", "teams": "Alpha vs Beta", "file": "lol/feed.zst"}])
    _csv(repo / "meta" / "games.csv", [{"title": "lol", "game_id": gid, "series_id": "S1", "game_number": "1",
                                         "winner_team_id": "1", "session_valid": "True", "team1_id": "1", "team1_name": "Alpha",
                                         "team1_side": "blue", "team2_id": "2", "team2_name": "Beta"}])
    _csv(repo / "meta" / "rosters.csv", [{"title": "lol", "participation_status": "active", "game_id": gid,
                                           "team_id": "1", "side": "blue", "player_name": f"P{i}",
                                           "character_name": champion, "player_id": f"p{i}"}
                                          for i, champion in enumerate(("Viego", "Lulu", "Jax", "Jinx", "Azir"))])

    ddragon = {
        "UnpickedMarksman": (90, 10, 0, 2, 8, "ADC"),
        "UnpickedSupport": (0, 95, 5, 3, 8, "Support"),
    }
    monkeypatch.setattr(grid_loader, "fetch_meta", lambda: ddragon)
    db = tmp_path / "out.duckdb"
    monkeypatch.setattr(sys, "argv", ["grid_loader", str(repo), "--db", str(db), "--scope", "Alpha"])
    grid_loader.main()

    con = duckdb.connect(str(db), read_only=True)
    champions = dict(con.execute("SELECT id, role FROM champions").fetchall())
    assert set(champions) == {"Viego", "Lulu", "Jax", "Jinx", "Azir", *ddragon}
    assert champions["UnpickedMarksman"] == "ADC"
    assert champions["UnpickedSupport"] == "Support"
    con.close()
