#!/bin/sh
# Runs 2 then 3 through the shared Fireworks queue. Re-queues every 10 min ONLY on the free-tier
# "out of capacity" 409; any other failure stops the chain. Gives up after 6 hours per run. Free tier only.
FWQ=${FWQ:-../../../tools/fireworks-queue/fwq.py}  # shared queue in the parent workspace (not in this repo)
PY=${PY:-python3}  # needs fireworks-ai[training] + fireworks-training-cookbook
. ${FIREWORKS_ENV:?set FIREWORKS_ENV to the file exporting FIREWORKS_API_KEY}
for kind in distill ctrl; do
  start=$(date +%s); n=0
  while :; do
    n=$((n+1)); log=logs/train_${kind}.log
    echo "$(date '+%H:%M:%S') $kind attempt $n"
    python3 $FWQ run --model inkling-2-small --project align-chat-RL --est-min 120 \
      --purpose "drift pilot $kind SFT + held-out eval (attempt $n)" -- $PY train.py $kind > $log 2>&1
    rc=$?
    if [ $rc -eq 0 ]; then echo "$(date '+%H:%M:%S') $kind DONE"; break; fi
    if ! grep -q "out of capacity" $log; then echo "$(date '+%H:%M:%S') $kind FAILED rc=$rc (not capacity); stopping"; exit 1; fi
    cp $log logs/train_${kind}_capacity_attempt$n.log
    if [ $(( $(date +%s) - start )) -gt 21600 ]; then echo "$(date '+%H:%M:%S') $kind GAVE UP after 6h of capacity errors"; exit 2; fi
    echo "$(date '+%H:%M:%S') $kind capacity full; retry in 10 min"; sleep 600
  done
done
echo "$(date '+%H:%M:%S') CHAIN COMPLETE"
