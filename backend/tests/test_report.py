import pytest
from fastapi.testclient import TestClient

from app import main, report
from app.db import memory_con


@pytest.fixture(scope="module")
def con():
    return memory_con()


def test_build_report_has_team_starters_and_sections(con):
    text = report.build_report(con, "T1")
    dataset_games = con.execute("SELECT count(DISTINCT game_id) FROM picks WHERE team='T1'").fetchone()[0]
    feed_games = con.execute("SELECT count(*) FROM macro WHERE team='T1'").fetchone()[0]

    assert "# T1 Scouting Report" in text
    assert f"Games in dataset: {dataset_games}" in text
    assert f"Games with feed data (bans, KDA, macro): {feed_games}" in text
    for role in ("Top", "Jungle", "Mid", "ADC", "Support"):
        assert f"| {role} |" in text
    for heading in (
        "## Starters",
        "## Side tendencies",
        f"## Macro tendencies (feed data, {feed_games} games)",
        "## Deny first",
    ):
        assert heading in text


def test_build_report_explains_missing_macro_data():
    con = memory_con()
    con.execute("DELETE FROM macro WHERE team = ?", ["T1"])

    text = report.build_report(con, "T1")

    assert "No feed data for this team yet, so macro tendencies are unavailable. Picks, sides, win rates and pools are still shown." in text
    assert "Voidgrub-first:" not in text
    assert "Dragon-first:" not in text
    assert "Most common jungle opening:" not in text


def test_report_endpoint_returns_markdown_attachment(con, monkeypatch):
    monkeypatch.setattr(main, "db", lambda: con.cursor())
    response = TestClient(main.app).get("/api/report/T1")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/markdown")
    assert 'attachment; filename="scouting-report-T1.md"' == response.headers["content-disposition"]
    assert "# T1 Scouting Report" in response.text


def test_unknown_team_report_returns_404(con, monkeypatch):
    monkeypatch.setattr(main, "db", lambda: con.cursor())
    response = TestClient(main.app).get("/api/report/unknown")

    assert response.status_code == 404