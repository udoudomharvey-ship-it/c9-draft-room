#!/usr/bin/env bash
# Read-only project health check. Works from any directory. Changes nothing.
PROJECT="$HOME/c9"
BACKEND="$PROJECT/backend"
FRONTEND="$PROJECT/frontend"
GRID_REPO="$HOME/stl-hackathon-2026-grid-starter"
DB="${C9_DB:-$HOME/c9-data/grid.duckdb}"

ok()  { printf '  [ok]   %s\n' "$1"; }
bad() { printf '  [FAIL] %s\n' "$1"; }
hr()  { printf '\n== %s ==\n' "$1"; }

hr "1. Paths"
for d in "$PROJECT" "$BACKEND" "$FRONTEND" "$BACKEND/.venv" "$FRONTEND/node_modules" "$GRID_REPO/meta" "$HOME/c9-data"; do
  [ -d "$d" ] && ok "$d" || bad "missing folder: $d"
done
for f in "$BACKEND/app/main.py" "$BACKEND/app/grid_loader.py" "$BACKEND/tests/test_loader.py" "$FRONTEND/app/page.tsx" "$FRONTEND/lib/draft.ts" "$PROJECT/README.md" "$DB"; do
  [ -f "$f" ] && ok "$f" || bad "missing file: $f"
done

hr "2. Versions"
python3 --version; node --version 2>&1; npm --version 2>&1
grep -m1 '"next"' "$FRONTEND/package.json"

hr "3. Backend tests   (cd $BACKEND)"
if [ -f "$BACKEND/.venv/bin/activate" ]; then
  ( cd "$BACKEND" && source .venv/bin/activate && python -m pytest -q >/tmp/c9_backend_tests.log 2>&1 \
      && ok "$(tail -1 /tmp/c9_backend_tests.log)" || { bad "pytest"; tail -15 /tmp/c9_backend_tests.log; } )
else bad "no virtualenv: cd $BACKEND && python3 -m venv .venv && source .venv/bin/activate && pip install --only-binary=:all: -r requirements.txt"; fi

hr "4. Frontend tests and typecheck   (cd $FRONTEND)"
if [ -d "$FRONTEND/node_modules" ]; then
  ( cd "$FRONTEND" && npm test --silent >/tmp/c9_front_tests.log 2>&1 \
      && ok "vitest: $(grep -E 'Tests ' /tmp/c9_front_tests.log | tail -1)" || { bad "vitest"; tail -12 /tmp/c9_front_tests.log; } )
  ( cd "$FRONTEND" && npm run typecheck --silent >/tmp/c9_typecheck.log 2>&1 \
      && ok "typecheck clean" || { bad "typecheck"; tail -10 /tmp/c9_typecheck.log; } )
else bad "no node_modules: cd $FRONTEND && npm install"; fi

hr "5. Real-data database   ($DB)"
if [ -f "$DB" ] && [ -f "$BACKEND/.venv/bin/activate" ]; then
  ( cd "$BACKEND" && source .venv/bin/activate && python - "$DB" <<'PY'
import sys, duckdb
c = duckdb.connect(sys.argv[1], read_only=True)
q = lambda s: c.execute(s).fetchone()[0]
print("  games:", q("select count(*) from games"), "| pick rows:", q("select count(*) from picks"), "| teams:", q("select count(distinct team) from picks"))
print("  bans:", q("select count(*) from bans"), "| macro rows:", q("select count(*) from macro"), "| picks with KDA:", q("select count(*) from picks where kills is not null"))
try:
    print("  champions:", q("select count(*) from champions"), "| without damage data:", q("select count(*) from champions where ad=0 and ap=0"))
except Exception:
    print("  [FAIL] champions table has no damage columns: rebuild with the loader (step 7)")
print("  Cloud9 players with more than one role:", q("select count(*) from (select player from picks where team like 'Cloud9%' group by 1 having count(distinct role) > 1)"))
PY
  )
else bad "database or venv missing"; fi

hr "6. Running services"
if curl -sf localhost:8000/api/health >/dev/null; then
  ok "API on :8000"
  echo "  teams: $(curl -s localhost:8000/api/teams | head -c 120)"
  curl -s localhost:8000/api/champions | python3 -c 'import sys,json;d=json.load(sys.stdin);print("  ",len(d),"champions,",sum(1 for c in d if c["ad"] or c["ap"]),"with damage data")' 2>/dev/null
else bad "API not running. Start: cd $BACKEND && source .venv/bin/activate && C9_DB=$DB uvicorn app.main:app --port 8000"; fi
FOUND=0; for p in 3000 3001; do curl -sf -o /dev/null "localhost:$p" && { ok "frontend on :$p"; FOUND=1; }; done
[ $FOUND -eq 0 ] && bad "frontend not running. Start: cd $FRONTEND && npm run dev"

hr "7. Licence safety (no GRID data inside the project)"
BAD=$(find "$PROJECT" \( -path '*/node_modules' -o -path '*/.venv' \) -prune -o \( -name '*.zst' -o -name '*.jsonl' -o -name '*.parquet' -o -name rosters.csv -o -name games.csv -o -name grid.duckdb \) -print 2>/dev/null)
[ -z "$BAD" ] && ok "no data files inside $PROJECT" || { bad "data files inside the project:"; echo "$BAD"; }
grep -q 'stl-hackathon-2026-grid-starter' "$PROJECT/.gitignore" 2>/dev/null && ok ".gitignore covers the data folder" || bad ".gitignore missing data rules"

hr "8. Git   (cd $PROJECT)"
if [ -d "$PROJECT/.git" ]; then ( cd "$PROJECT" && git status -s | head -15; git log --oneline | head -3 ); else echo "  not a git repo yet"; fi

hr "9. Machine"
df -h / | tail -1; free -h | head -2
echo; echo "Done. Full output saved to /tmp/c9-status.txt"
