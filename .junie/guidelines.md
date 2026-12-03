# Project guidelines for Junie

- Work only inside this repository. Never read or copy files from ~/stl-hackathon-2026-grid-starter or ~/c9-data: the GRID data is licensed for the hackathon and must not be committed or sent to external services.
- Backend: Python (FastAPI + DuckDB) in `backend/`. Run tests with `cd backend && source .venv/bin/activate && python -m pytest -q`. Put new tests in `backend/tests/`.
- Frontend: Next.js + TypeScript + Tailwind 3 + Zustand in `frontend/`. Run `cd frontend && npm run typecheck && npm test`.
- Fearless draft rules live in `frontend/lib/draft.ts` as a pure state machine. Keep UI logic out of it and cover any change with vitest tests.
- Make minimal, reviewable changes. Add or update tests with every change and report exact test counts.
- Never commit generated data, `.duckdb` files, `.env` files or API keys.
