#!/usr/bin/env bash
# Resume this project's work after a Claude usage window resets.
#
# Claude Code emits a `rate_limit_event` carrying `resetsAt` (unix seconds) and
# `rateLimitType` (e.g. "five_hour"). This script sleeps until that moment and
# then continues the most recent conversation in this directory.
#
#   ./scripts/resume-on-limit.sh                       # sleep 5h, then resume
#   ./scripts/resume-on-limit.sh 1788914400            # sleep until that epoch
#   ./scripts/resume-on-limit.sh 1788914400 "carry on" # custom continuation
#
# Run it in the background so it survives the current shell:
#   nohup ./scripts/resume-on-limit.sh 1788914400 > resume.log 2>&1 &
set -euo pipefail

RESETS_AT="${1:-}"
PROMPT="${2:-Continue exactly where you left off. Re-read IMPLEMENTATION.md and FINDINGS.md for context, then carry on with the remaining work.}"
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

now=$(date +%s)
if [[ -n "$RESETS_AT" ]]; then
  sleep_for=$(( RESETS_AT - now + 60 ))   # a minute of slack past the reset
else
  sleep_for=$(( 5 * 60 * 60 + 60 ))
fi
(( sleep_for < 0 )) && sleep_for=0

echo "[resume] now=$now target=$((now + sleep_for)) sleeping ${sleep_for}s"
sleep "$sleep_for"

cd "$PROJECT_DIR"
echo "[resume] resuming in $PROJECT_DIR at $(date)"
exec claude --continue -p "$PROMPT" --permission-mode bypassPermissions
