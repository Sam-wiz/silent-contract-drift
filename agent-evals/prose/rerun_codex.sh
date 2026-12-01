#!/bin/bash
# Resume only the Codex half of rerun_isolated.sh (paused 2026-12-01 while
# Codex was failing turns). Completed 12-turn sessions are skipped.
cd "$(dirname "$0")"
ARMS="a b d e f g" NO_SUMMARY=1 ./run_close.sh gpt-6-luna luna codex
ARMS="a g" ENVS_LIST="retention billing_code shipping_code" NO_SUMMARY=1 ./run_close.sh gpt-6-luna luna codex
ARMS="a g" ENVS_LIST="billing orders shipping billing_ind orders_ind shipping_ind" NO_SUMMARY=1 ./run_close.sh gpt-6.2-sol sol codex
