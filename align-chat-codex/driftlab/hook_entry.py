"""Absolute-path native hook launcher, usable from a checkout or installed wheel."""
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from driftlab.guard import Guard, main

if __name__ == "__main__":
    if sys.argv[1:]:
        raise SystemExit(main([*sys.argv[1:], "hook"]))
    # Bundled plugin invocation: anchor state at the nearest project marker.
    event = json.load(sys.stdin)
    cwd = Path(event.get("cwd", str(Path.cwd()))).resolve()
    root = next((p for p in (cwd, *cwd.parents) if (p / ".driftlab").exists() or (p / ".git").exists()), cwd)
    guard = Guard(root)
    try:
        print(json.dumps(guard.handle(event)))
    finally:
        guard.close()
