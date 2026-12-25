#!/usr/bin/env python3
"""Run or resume the fixed GPT-5.5 native coding study."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from driftlab.native_study import run_case, run_study

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--workers", type=int, choices=[1, 2], default=2)
    parser.add_argument("--timeout", type=float, default=600)
    parser.add_argument("--preflight", action="store_true")
    args = parser.parse_args()
    if args.preflight:
        result = run_case(args.output.resolve(), {"files": 5, "delay": 0, "prompt": "plain", "seed": 17819}, args.timeout)
        print(json.dumps(result, indent=2))
        raise SystemExit(0 if result["status"] == "completed" else 1)
    result = run_study(args.output.resolve(), args.workers, args.timeout)
    print(json.dumps({k: v for k, v in result.items() if k != "results"}, indent=2))
    raise SystemExit(0 if result["completed"] == 16 else 1)
