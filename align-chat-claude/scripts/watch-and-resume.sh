#!/usr/bin/env bash
# Poll for the usage window to reopen, then resume. Use this when you do not
# know `resetsAt` -- it retries a trivial call until it stops being refused.
#
#   nohup ./scripts/watch-and-resume.sh > resume.log 2>&1 &
set -euo pipefail

INTERVAL="${ADRIFT_RESUME_INTERVAL:-600}"   # 10 minutes
PROMPT="${1:-Continue exactly where you left off and carry on with the remaining work.}"
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

while true; do
  if claude -p "ok" --model haiku --max-turns 1 >/dev/null 2>&1; then
    echo "[resume] window is open at $(date); resuming"
    exec claude --continue -p "$PROMPT" --permission-mode bypassPermissions
  fi
  echo "[resume] still limited at $(date); retrying in ${INTERVAL}s"
  sleep "$INTERVAL"
done
