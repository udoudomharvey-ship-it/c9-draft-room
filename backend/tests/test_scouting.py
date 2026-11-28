import pytest
from app import analysis, scouting
from app.db import memory_con
from app.roles import infer_roles


@pytest.fixture(scope="module")
def con():
    return memory_con()


def test_roles_complete_per_team_game(con):
    assert all(n == 5 for *_, n in con.execute("SELECT game_id, team, count(DISTINCT role) FROM picks GROUP BY 1,2").fetchall())


def test_infer_roles_smite_and_fallback():
    r = infer_roles([{"champion": "Jinx"}, {"champion": "Ahri"}, {"champion": "Aatrox"}, {"champion": "Lulu"}, {"champion": "Jax", "smite": True}])
    assert r == ["ADC", "Mid", "Top", "Support", "Jungle"]
    assert sorted(infer_roles([{"champion": "Jax"}, {"champion": "Aatrox"}, {"champion": "Ornn"}, {"champion": "Gnar"}, {"champion": "KSante"}])) == sorted(["Top", "Jungle", "Mid", "ADC", "Support"])


def test_pool_games_sum_per_player(con):
    pools = scouting.player_pools(con, "C9")
    assert len(pools) == 5
    for pl in pools:
        assert sum(c["games"] for c in pl["pool"]) == pl["games"]
        assert all(0 <= c["win_rate"] <= 100 for c in pl["pool"])


def test_side_games_add_up(con):
    s = scouting.side_tendencies(con, "T1")
    total = con.execute("SELECT count(DISTINCT game_id) FROM picks WHERE team='T1'").fetchone()[0]
    assert s["blue"]["games"] + s["red"]["games"] == total


def test_how_to_win_flags_locked(con):
    first = scouting.player_pools(con, "G2")[0]["pool"][0]["champion"]
    assert any(first in x["message"] for x in scouting.how_to_win(con, "G2", [first]))
    assert not [x for x in scouting.how_to_win(con, "G2", []) if x["player"] != "team"]


def test_analyze_bounds():
    r = analysis.analyze(["Jinx", "Orianna"], ["Rell"])
    assert abs(r["win_rate_delta"]) <= 15 and 35 <= r["predicted_win_rate"] <= 65
