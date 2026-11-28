#!/usr/bin/env bash
# Read-only health check: disk, memory, heaviest processes, project services. Changes nothing.
hr() { printf '\n== %s ==\n' "$1"; }

hr "Disk (real filesystems)"
df -hT -x tmpfs -x devtmpfs -x squashfs -x overlay 2>/dev/null

hr "Biggest folders in your home (top 10)"
du -h --max-depth=1 "$HOME" 2>/dev/null | sort -rh | head -10

hr "Biggest items in Downloads (top 8)"
du -sh "$HOME"/Downloads/* 2>/dev/null | sort -rh | head -8

hr "Memory and swap"
free -h
uptime

hr "Top 10 processes by memory"
ps -eo pid,user,%mem,%cpu,etime,comm --sort=-%mem | head -11

hr "Top 5 processes by CPU"
ps -eo pid,user,%cpu,%mem,etime,comm --sort=-%cpu | head -6

hr "Project and IDE processes"
pgrep -af '[p]ycharm|[w]ebstorm|[j]etbrains|[n]ext dev|[u]vicorn|[v]itest' | cut -c1-120 || true
[ -z "$(pgrep -f '[p]ycharm|[w]ebstorm|[n]ext dev|[u]vicorn')" ] && echo "(none running)"

if command -v docker >/dev/null 2>&1; then
  hr "Docker usage"
  docker system df 2>/dev/null || echo "(docker not reachable; try: sudo docker system df)"
fi

hr "Old snap revisions (safe to remove, can free GBs)"
snap list --all 2>/dev/null | awk '/disabled/ {print $1, $3}' || true
echo
echo "Next: ./c9-free.sh (preview) or ./c9-free.sh --go (stop things)."
