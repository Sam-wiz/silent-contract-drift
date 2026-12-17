#!/bin/sh
# Run a route script on NDIF from a frozen copy (nnsight re-reads the caller's source):
#   ./run_route.sh clean --n 4            (route.py)
#   ./run_route.sh route_any.py select
cd "$(dirname "$0")"
set -a; . ../../../river-keys/ndif_env; set +a
PY=${NDIF_PY:-$HOME/drift-evals/ndifvenv/bin/python}
case "$1" in *.py) SRC=$1; shift ;; *) SRC=route.py ;; esac
FROZEN=".frozen_route_$$.py"
cp "$SRC" "$FROZEN"
$PY "$FROZEN" "$@"
rc=$?
rm -f "$FROZEN"
exit $rc
