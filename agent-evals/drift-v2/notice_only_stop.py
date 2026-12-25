"""C4 AMENDMENT_03: Stop/SubagentStop wrapper for the notice-only arm.

Runs the unchanged read-lease 0.3 hook on the same Stop event, so the hook updates its state
and logs its usual `stop_block` (here a would-be block), then discards the hook's output and
returns nothing: Claude Code never sees a block decision. One record per call is appended to
READ_LEASE_DIR/stop_wrapper.log.jsonl. Its records carry "t" and "event" so the frozen scorer's
lease-log reader ignores them safely. Standard library only; usage: python3 -I this.py <hook>
"""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path


def main() -> int:
    hook = sys.argv[1]
    data = sys.stdin.buffer.read()
    try:
        ev = json.loads(data or b"{}").get("hook_event_name")
    except ValueError:
        ev = None
    p = subprocess.run([sys.executable, "-I", hook], input=data, capture_output=True, timeout=9)
    out = p.stdout
    try:
        decision = json.loads(out.decode().strip().splitlines()[-1]).get("decision") if out.strip() else None
    except (ValueError, IndexError, AttributeError):
        decision = "unparsed"
    rec = {"t": time.time(), "event": "wrapper_stop", "hook_event": ev, "hook_rc": p.returncode,
           "suppressed_decision": decision, "suppressed_sha256": hashlib.sha256(out).hexdigest(),
           "suppressed_bytes": len(out), "hook_stderr_bytes": len(p.stderr)}
    d = os.environ.get("READ_LEASE_DIR")
    if d:
        with (Path(d) / "stop_wrapper.log.jsonl").open("a") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001  never block, never crash the session
        sys.exit(0)
