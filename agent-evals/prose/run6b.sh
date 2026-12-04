#!/bin/bash
# Phase 6b: whole-session follow-ups on the Phase-5 driver (2026-12-02).
#   leak ablation   Sonnet, control, with one planted ancestor AGENTS.md (neutral / generic / specific)
#   effort          Sonnet --effort high; gpt-6.2-sol reasoning effort low and high
#   small on _ind   Haiku and Luna, control, on the indirect variants
# Resume-safe: sessions with a 12-turn grade are skipped.
cd "$(dirname "$0")"
mkdir -p results
job() {  # env arm rep model tag client effort projects planted
  local env=$1 arm=$2 rep=$3 model=$4 tag=$5 client=$6 effort=$7 projects=$8 planted=$9
  local run="$env-$arm-$tag"; [ "$rep" -gt 1 ] && run="$run-r$rep"
  python3 -c "import json,sys; g=json.load(open('results/$run.grade.json')); sys.exit(0 if g['transcript'].get('turns')==12 else 1)" 2>/dev/null && return 0
  local eflag=""; [ "$effort" != "-" ] && eflag="--effort $effort"
  ( [ "$projects" != "-" ] && export DRIFT_PROJECTS="$projects"
    [ "$planted" != "-" ] && export DRIFT_PLANTED="$planted"
    python3 drive.py "$env" "$arm" --rep "$rep" --tag "$tag" --model "$model" --client "$client" $eflag > "results/$run.log" 2>&1
    grep -q "failed; stopping" "results/$run.log" || python3 grade.py "$run" > /dev/null 2>&1 )
}
export -f job
claude_jobs() {
  for rep in 1 2 3; do for env in billing shipping billing_ind shipping_ind; do
    for kind in neutral generic specific; do
      echo "$env a $rep sonnet sonnet-leak$kind claude - $HOME/drift-evals/leak-$kind/projects $HOME/drift-evals/leak-$kind/AGENTS.md"
    done
    echo "$env a $rep sonnet sonnet-high claude high - -"
  done; done
  for rep in 1 2 3; do for env in billing_ind orders_ind shipping_ind; do
    echo "$env a $rep haiku haiku claude - - -"
  done; done
}
codex_jobs() {
  for rep in 1 2 3; do for env in billing_ind orders_ind shipping_ind; do
    echo "$env a $rep gpt-6.2-sol sol-low codex low - -"
    echo "$env a $rep gpt-6.2-sol sol-high codex high - -"
    echo "$env a $rep gpt-6-luna luna codex - - -"
  done; done
}
claude_jobs | xargs -P 3 -L 1 bash -c 'job "$@"' _ &
codex_jobs | xargs -P 3 -L 1 bash -c 'job "$@"' _ &
wait
