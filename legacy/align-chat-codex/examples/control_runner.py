#!/usr/bin/env python3
"""Example stdin/stdout adapter; deterministic CONTROL, not a model."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from driftlab.controls import read_all

if __name__ == "__main__":
    print(json.dumps(read_all(json.load(sys.stdin))))
