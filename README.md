# C9 Macro Scouting & Fearless Draft Room

League of Legends scouting and Fearless Draft tool for the Cloud9 x JetBrains hackathon.
FastAPI + DuckDB backend, Next.js (TypeScript, Tailwind 3, Zustand) frontend.

## What it does
- **Scouting:** opponent pick/ban tendencies by side, player champion pools (games, win rate, KDA), Voidgrub vs. Dragon priority, scuttle openings, and where players stood when objectives were taken.
- **Fearless draft (Bo3/Bo5):** strict 20-step pick/ban state machine. Champions picked in earlier games lock for both teams, and opponent pools shrink visibly (the "Pool Orrery").
- **Decision support:** AD/AP split, engage and scaling profile, estimated draft edge, and "How to win" callouts as opponent pools collapse.

## Quick start (sample data, works offline)
    docker compose up          # UI http://localhost:3000, API http://localhost:8000/docs

Local, no Docker:
    cd backend && python3 -m venv .venv && source .venv/bin/activate
    pip install --only-binary=:all: -r requirements.txt && python -m app.db
    uvicorn app.main:app --port 8000
    cd frontend && npm install && npm run dev        # use `npm install next@15.1.9` if npm warns about next

## Real GRID data (Python 3.14, or `pip install zstandard`)
The hackathon licence forbids committing the data or anything built from it. Keep it **next to** this repo.

    git clone --depth 1 --filter=blob:none --sparse https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git ~/stl-hackathon-2026-grid-starter
    cd ~/stl-hackathon-2026-grid-starter && git sparse-checkout set --no-cone /meta/ /lol/series.csv
    cd ~/c9/backend
    python -m app.grid_loader ~/stl-hackathon-2026-grid-starter --list-files > /tmp/files.txt     # default scope: Cloud9 series
    cd ~/stl-hackathon-2026-grid-starter && git sparse-checkout add $(head -n 10 /tmp/files.txt)  # repeat per batch of 10
    cd ~/c9/backend && python -m app.grid_loader ~/stl-hackathon-2026-grid-starter                # writes ~/c9-data/grid.duckdb
    C9_DB=$HOME/c9-data/grid.duckdb uvicorn app.main:app --port 8000

`--scope "Cloud9,LYON"` or `--scope all` widens which series feeds are parsed (KDA, bans, objectives). Picks, sides and win rates cover every team from the metadata CSVs alone.

## How the data is used
- **Roles:** GRID roster order is not lane order, so each player's role is learned from the champions they play, then every team-game gets five distinct roles (98% agreement with known champions).
- **Macro:** Voidgrub/Dragon first and scuttle opening come from objective events; the positioning map uses player positions at objective kills. The feeds contain no ward events.
- **Champion damage/engage/scaling:** estimates derived from Riot Data Dragon, with hand-set values for 25 common champions. Treat the draft edge as a heuristic.

## Tests
    cd backend && python -m pytest -q      # roles, aggregations, analyzer, loader on a fake fixture
    cd frontend && npm test && npm run typecheck

## Layout
`backend/app/{db,grid_loader,ddragon,scouting,analysis,roles,main}.py`, `frontend/lib/draft.ts` (pure state machine), `frontend/lib/store.ts` (Zustand), `frontend/app/page.tsx`.

## Legal
This project isn’t endorsed by Riot Games and doesn’t reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.

Code is MIT licensed (see LICENSE). GRID match data is licensed separately and is not part of this repository.

## Demo helper
Open the app with `?demo=1` (for example `http://localhost:3000/?demo=1`) to show an "Auto-fill draft (demo)" button that completes the current draft with legal picks, so a full Bo3 can be walked through quickly. It is hidden by default.
