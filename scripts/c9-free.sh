#!/usr/bin/env bash
# Stops the heavy things THIS project starts. Preview by default; nothing is touched without --go.
#   ./c9-free.sh            preview what would be stopped
#   ./c9-free.sh --go       ask nicely (SIGTERM), then docker compose down
#   ./c9-free.sh --go --force   also SIGKILL anything that ignores SIGTERM
# Only your own processes matching the patterns below are touched. Nothing else is killed.
ME="${USER:-$(id -un)}"
GO=0; FORCE=0
for a in "$@"; do case "$a" in --go) GO=1;; --force) FORCE=1;; *) echo "unknown option: $a"; exit 1;; esac; done

PATTERNS=( '[p]ycharm' '[w]ebstorm' '[j]etbrains' '[n]ext dev' '[n]ext-server' '[u]vicorn' '[v]itest' )

echo "Matching processes (owner: $ME):"
FOUND=0
for p in "${PATTERNS[@]}"; do
  if pgrep -u "$ME" -af "$p" >/dev/null; then pgrep -u "$ME" -af "$p" | cut -c1-110; FOUND=1; fi
done
[ $FOUND -eq 0 ] && echo "  (none)"

COMPOSE_DIR="$HOME/c9"
if command -v docker >/dev/null 2>&1 && [ -f "$COMPOSE_DIR/docker-compose.yml" ]; then
  echo; echo "Docker compose project: $COMPOSE_DIR"; (cd "$COMPOSE_DIR" && docker compose ps 2>/dev/null)
fi

if [ $GO -eq 0 ]; then
  echo; echo "Preview only. Save your work in the IDEs, then run: ./c9-free.sh --go"; exit 0
fi

echo; echo "Stopping (SIGTERM)..."
for p in "${PATTERNS[@]}"; do pkill -TERM -u "$ME" -f "$p" 2>/dev/null; done
if command -v docker >/dev/null 2>&1 && [ -f "$COMPOSE_DIR/docker-compose.yml" ]; then
  (cd "$COMPOSE_DIR" && docker compose down 2>/dev/null)
fi
sleep 6

LEFT=0
for p in "${PATTERNS[@]}"; do
  if pgrep -u "$ME" -f "$p" >/dev/null; then
    LEFT=1
    if [ $FORCE -eq 1 ]; then pkill -KILL -u "$ME" -f "$p"; echo "  force-killed: $p"; else echo "  still running: $p"; fi
  fi
done
[ $LEFT -eq 1 ] && [ $FORCE -eq 0 ] && echo "Some processes ignored the request. Re-run with --go --force if you are sure."

echo; free -h | head -2
echo; echo "Optional manual cleanup (these delete data, so run only if you want to):"
echo "  sudo apt clean && sudo journalctl --vacuum-size=200M"
echo "  docker system prune        # removes stopped containers and unused images"
