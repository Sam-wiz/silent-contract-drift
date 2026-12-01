#!/bin/bash
# Resume only the Claude half of rerun_isolated.sh. Completed 12-turn sessions are skipped.
cd "$(dirname "$0")"
ARMS="a b c d e f g" NO_SUMMARY=1 ./run_close.sh haiku haiku claude
ARMS="a g" ENVS_LIST="retention billing_code shipping_code" NO_SUMMARY=1 ./run_close.sh haiku haiku claude
ARMS="a g" ENVS_LIST="billing orders shipping billing_ind orders_ind shipping_ind" NO_SUMMARY=1 ./run_close.sh sonnet sonnet claude
