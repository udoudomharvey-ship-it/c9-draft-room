from functools import lru_cache
from typing import List
import duckdb
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi.responses import PlainTextResponse
from . import analysis, report, scouting
from .champs import CHAMPS
from .db import get_con

app = FastAPI(title="C9 Macro Scouting & Fearless Draft")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000", "http://localhost:3001", "http://127.0.0.1:3000"],
                   allow_methods=["*"], allow_headers=["*"])


@lru_cache(maxsize=1)
def _con():
    return get_con()


def db():
    return _con().cursor()  # per-request cursor: thread-safe


class AnalyzeIn(BaseModel):
    picks: List[str] = []
    enemy: List[str] = []


def _teams() -> List[str]:
    return [r[0] for r in db().execute("SELECT DISTINCT team FROM picks ORDER BY 1").fetchall()]


def _team(t: str) -> str:
    if t not in _teams():
        raise HTTPException(404, f"Unknown team {t}")
    return t


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/teams")
def teams():
    return _teams()


def _meta():
    """{id: (role, ad, ap, true, engage, scaling)} from the champions table, or None for older databases."""
    try:
        return {i: (r, ad, ap, t, e, sc) for i, r, ad, ap, t, e, sc in db().execute(
            "SELECT id, role, ad, ap, true_dmg, engage, scaling FROM champions").fetchall()}
    except duckdb.Error:
        return None


@app.get("/api/champions")
def champions():
    m = _meta()
    if m is None:
        try:
            m = {i: (r, 0, 0, 0, 0, 0) for i, r in db().execute("SELECT id, role FROM champions").fetchall()}
        except duckdb.Error:
            m = dict(CHAMPS)
    return [{"id": k, "role": v[0], "ad": v[1], "ap": v[2], "true": v[3], "engage": v[4], "scaling": v[5]}
            for k, v in sorted(m.items(), key=lambda kv: (kv[1][0], kv[0]))]


@app.get("/api/scout/{team}")
def scout(team: str):
    c, t = db(), _team(team)
    return {"team": t, "sides": scouting.side_tendencies(c, t), "pools": scouting.player_pools(c, t), "macro": scouting.macro_context(c, t)}


@app.get("/api/howtowin/{team}")
def how_to_win(team: str, locked: str = Query("")):
    return scouting.how_to_win(db(), _team(team), [x for x in locked.split(",") if x])


@app.get("/api/forecast/{team}")
def fearless_forecast(team: str, locked: str = Query("")):
    return scouting.fearless_forecast(db(), _team(team), [x for x in locked.split(",") if x])


@app.get("/api/report/{team}", response_class=PlainTextResponse)
def scouting_report(team: str):
    t = _team(team)
    return PlainTextResponse(
        report.build_report(db(), t),
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="scouting-report-{t}.md"'},
    )


@app.post("/api/analyze")
def analyze(body: AnalyzeIn):
    return analysis.analyze(body.picks, body.enemy, _meta())
