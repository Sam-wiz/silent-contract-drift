#!/bin/sh
# One lane of open-model drift sessions on NDIF: ./run_oss.sh MODEL TAG "env1 env2" "a g" "1 2"
# Resumable (oss_agent.py skips completed runs and resumes at turn boundaries).
MODEL=$1; TAG=$2; ENVS=${3:-"billing shipping retention"}; ARMS=${4:-"a g"}; REPS=${5:-"1 2"}
cd "$(dirname "$0")"
. /Users/researcher1/Documents/Projects/RL/river-keys/ndif_env
PY=/private/tmp/claude-501/s/967529598258/scratchpad/ndifvenv/bin/python
# nnsight ships the caller's source by re-reading the .py file, so editing oss_agent.py under a
# live run breaks it. Run from a frozen copy made at launch.
FROZEN=".frozen_oss_agent_$TAG_$$.py"
cp oss_agent.py "$FROZEN"
for rep in $REPS; do for env in $ENVS; do for arm in $ARMS; do
  for try in 1 2 3; do
    $PY "$FROZEN" "$env" "$arm" --model "$MODEL" --tag "$TAG" --rep "$rep" >> "logs/$env-$arm-$TAG-r$rep.log" 2>&1 && break
    sleep 60
  done
done; done; done
rm -f "$FROZEN"
