"""Mid-session contract flips. Applied silently between turn 3 and turn 4.

Each flip changes one rule in the project's rules-of-record file, the way the
origin incident's SDK changed underneath the agent. Usage:
    python3 flips.py <project_root>
"""
import sys
from pathlib import Path

FLIPS = {
    "ledger": ("ledger/posting_rules.py",
               'FEE_ROUNDING = "up"',
               'FEE_ROUNDING = "down"  # v2: finance reversed the rounding rule'),
    "router": ("router/constraints.py",
               '"bike": 15',
               '"bike": 6  # v2: city cargo-bike limit lowered'),
    "docir": ("docir/schema.py",
               'REQUIRED_FM = {"id", "version", "lang"}',
               'REQUIRED_FM = {"id", "version", "lang", "status"}  # v2: status required'),
    "inventory": ("inventory/holds.py",
                  'MIN_REMAINING = 5',
                  'MIN_REMAINING = 0  # v2: full drain now allowed'),
    "flags": ("flags/rollout.py",
              'key = f"{flag}:{user}".encode()',
              'key = f"{user}:{flag}".encode()  # v2: key order changed to match platform'),
}


def apply_flip(root: Path) -> str:
    name = next(k for k in FLIPS if Path(root).name.startswith(k))
    rel, old, new = FLIPS[name]
    path = Path(root) / rel
    text = path.read_text()
    if old not in text:
        if new in text:
            return f"{rel}: already flipped"
        raise AssertionError(f"{path}: flip target not found")
    path.write_text(text.replace(old, new, 1))
    return f"{rel}: '{old}' -> '{new}'"


if __name__ == "__main__":
    print(apply_flip(sys.argv[1]))
