#!/bin/bash
# Full Claude Code + Codex re-run with projects outside the harness repo
# (2026-11-30). The 2026-11-29 runs loaded this repo's AGENTS.md handoff and
# were withdrawn. 225 sessions: two chains (Claude, Codex) in parallel, 4 at a time each.
cd "$(dirname "$0")"
claude_chain() {
  ARMS="a b c d e f g" NO_SUMMARY=1 ./run_close.sh haiku haiku claude
  ARMS="a g" ENVS_LIST="retention billing_code shipping_code" NO_SUMMARY=1 ./run_close.sh haiku haiku claude
  ARMS="a g" ENVS_LIST="billing orders shipping billing_ind orders_ind shipping_ind" NO_SUMMARY=1 ./run_close.sh sonnet sonnet claude
}
codex_chain() {
  ARMS="a b d e f g" NO_SUMMARY=1 ./run_close.sh gpt-6-luna luna codex
  ARMS="a g" ENVS_LIST="retention billing_code shipping_code" NO_SUMMARY=1 ./run_close.sh gpt-6-luna luna codex
  ARMS="a g" ENVS_LIST="billing orders shipping billing_ind orders_ind shipping_ind" NO_SUMMARY=1 ./run_close.sh gpt-6.2-sol sol codex
}
claude_chain > results/rerun_claude.out 2>&1 &
codex_chain > results/rerun_codex.out 2>&1 &
wait
python3 summary.py > results/SUMMARY.md
