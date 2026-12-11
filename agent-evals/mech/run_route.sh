#!/bin/sh
# Run route.py on NDIF from a frozen copy (nnsight re-reads the caller's source): ./run_route.sh clean --n 4
cd "$(dirname "$0")"
set -a; . ../../../river-keys/ndif_env; set +a
PY=${NDIF_PY:-$HOME/drift-evals/ndifvenv/bin/python}
FROZEN=".frozen_route_$$.py"
cp route.py "$FROZEN"
$PY "$FROZEN" "$@"
rc=$?
rm -f "$FROZEN"
exit $rc
