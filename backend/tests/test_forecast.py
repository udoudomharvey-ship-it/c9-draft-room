import pytest
from fastapi.testclient import TestClient

from app import main, scouting
from app.db import memory_con


@pytest.fixture(scope="module")
def con():
    return memory_con()


def test_unlocked_forecast_is_full_and_low_risk(con):
    forecasts = scouting.fearless_forecast(con, "T1", [])

    assert len(forecasts) == 5
    assert all(forecast["available_pct"] == 100 for forecast in forecasts)
    assert all(forecast["risk"] == "low" for forecast in forecasts)


def test_locking_a_starters_top_eight_is_critical(con):
    player = scouting.player_pools(con, "T1")[0]
    locked = [champ["champion"] for champ in player["pool"][:8]]

    forecast = next(
        row for row in scouting.fearless_forecast(con, "T1", locked)
        if row["player"] == player["player"]
    )

    assert forecast["champions"] == []
    assert forecast["available_pct"] == 0
    assert forecast["risk"] == "critical"


def test_unknown_team_forecast_returns_404(con, monkeypatch):
    monkeypatch.setattr(main, "db", lambda: con.cursor())

    response = TestClient(main.app).get("/api/forecast/unknown")

    assert response.status_code == 404