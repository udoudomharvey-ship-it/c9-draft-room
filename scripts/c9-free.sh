#!/usr/bin/env bash
# Stops this project's app processes. Preview by default; nothing is touched without --go.
#   ./c9-free.sh                 preview what would be stopped
#   ./c9-free.sh --go            send SIGTERM, then docker compose down
#   ./c9-free.sh --go --force    also SIGKILL matching processes still running
#   ./c9-free.sh --go --ides     also stop IDE processes (explicit opt-in)
ME=$(id -un)
MY_UID=$(id -u)
GO=0; FORCE=0; IDES=0
for a in "$@"; do
  case "$a" in
    --go) GO=1;;
    --force) FORCE=1;;
    --ides) IDES=1;;
    *) echo "unknown option: $a"; exit 1;;
  esac
done

COMPOSE_DIR="$HOME/c9"
PROJECT_DIR=$(readlink -e -- "$COMPOSE_DIR" 2>/dev/null || true)
PIDS=(); PROCESS_TYPES=(); PROCESS_COMMANDS=()

collect_processes() {
  PIDS=(); PROCESS_TYPES=(); PROCESS_COMMANDS=()
  for proc in /proc/[0-9]*; do
    pid=${proc##*/}
    uid=$(stat -c %u "$proc" 2>/dev/null) || continue
    [ "$uid" = "$MY_UID" ] || continue
    mapfile -d '' -t args < "$proc/cmdline" 2>/dev/null || continue
    ((${#args[@]})) || continue

    process_type=
    for arg in "${args[@]}"; do
      base=${arg##*/}
      case "$base" in
        next|next-server) process_type=next; break;;
        uvicorn) process_type=uvicorn; break;;
        vitest|vitest.*) process_type=vitest; break;;
      esac
    done

    if [ -n "$process_type" ]; then
      [ -n "$PROJECT_DIR" ] || continue
      cwd=$(readlink -e -- "$proc/cwd" 2>/dev/null) || continue
      [[ "$cwd" == "$PROJECT_DIR" || "$cwd" == "$PROJECT_DIR/"* ]] || continue
    elif [ "$IDES" -eq 1 ]; then
      command_text=$(printf '%s ' "${args[@]}")
      command_lower=${command_text,,}
      case "$command_lower" in
        *pycharm*|*webstorm*|*jetbrains*) process_type=IDE;;
      esac
      [ -n "$process_type" ] || continue
    else
      continue
    fi

    printf -v command_text '%q ' "${args[@]}"
    PIDS+=("$pid")
    PROCESS_TYPES+=("$process_type")
    PROCESS_COMMANDS+=("${command_text% }")
  done
}

show_processes() {
  if ((${#PIDS[@]} == 0)); then
    echo "  (none)"
    return
  fi
  for i in "${!PIDS[@]}"; do
    printf '  PID %s [%s] %s\n' "${PIDS[i]}" "${PROCESS_TYPES[i]}" "${PROCESS_COMMANDS[i]}"
  done
}

collect_processes
echo "Processes that would be stopped (owner: $ME):"
show_processes

if command -v docker >/dev/null 2>&1 && [ -f "$COMPOSE_DIR/docker-compose.yml" ]; then
  echo; echo "Docker Compose containers that would be removed by down ($COMPOSE_DIR):"
  (cd "$COMPOSE_DIR" && docker compose ps --all 2>/dev/null) || true
fi

if [ "$GO" -eq 0 ]; then
  echo; echo "Preview only. Run ./c9-free.sh --go to stop the listed processes and Compose project."
  exit 0
fi

echo; echo "Stopping matching processes (SIGTERM)..."
collect_processes
for pid in "${PIDS[@]}"; do kill -TERM "$pid" 2>/dev/null || true; done
if command -v docker >/dev/null 2>&1 && [ -f "$COMPOSE_DIR/docker-compose.yml" ]; then
  (cd "$COMPOSE_DIR" && docker compose down 2>/dev/null)
fi
sleep 6

collect_processes
if ((${#PIDS[@]})); then
  if [ "$FORCE" -eq 1 ]; then
    for i in "${!PIDS[@]}"; do
      kill -KILL "${PIDS[i]}" 2>/dev/null || true
      echo "  force-killed PID ${PIDS[i]} [${PROCESS_TYPES[i]}]"
    done
  else
    echo "Still running (re-run with --go --force only if you are sure):"
    show_processes
  fi
fi

echo; free -h | head -2
echo; echo "Optional manual cleanup (these delete data, so run only if you want to):"
echo "  sudo apt clean && sudo journalctl --vacuum-size=200M"
echo "  docker system prune        # removes stopped containers and unused images"
