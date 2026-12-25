"""AMENDMENT_04 addendum A2 pause trigger: run the A2 audit after every finished session during t8-t13.

Tails the driver log. On each session record line it suspends the driver (SIGSTOP, so no new session can be set up),
runs the A2 scan over all session directories, appends the result to a14_watch.jsonl, and resumes the driver (SIGCONT)
if nothing is flagged. If anything is flagged the driver stays suspended and the watcher exits with code 3, so the
flag is reported before any further session starts. The driver itself is unchanged.

Usage: python3 -I tools/oss_a2_watch.py <driver_pid> <driver_log>
"""
import json
import os
import signal
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oss_cd_audit_a2 as A  # noqa: E402

SESS = Path.home() / "drift-evals/oss-screen/sessions"
OUT = Path.home() / "drift-evals/oss-screen/a2_watch.jsonl"


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def main():
    pid, log = int(sys.argv[1]), Path(sys.argv[2])
    pos = 0
    while True:
        lines = []
        if log.exists():
            with log.open() as f:
                f.seek(pos)
                chunk = f.read()
                cut = chunk.rfind("\n") + 1
                pos += len(chunk[:cut].encode()) if cut else 0
                lines = chunk[:cut].splitlines()
        for ln in lines:
            if ln.startswith('{"task"'):
                os.kill(pid, signal.SIGSTOP)
                try:
                    res = A.scan(SESS)
                except Exception as e:  # an audit failure also pauses
                    res = {"error": repr(e), "flagged_unstopped": ["audit_error"]}
                rec = {"t": time.time(), "after": json.loads(ln), "flagged": res.get("flagged_unstopped"),
                       "bash_calls_scanned": res.get("bash_calls_scanned"),
                       "sessions_scanned": len(res.get("sessions_scanned") or [])}
                with OUT.open("a") as f:
                    f.write(json.dumps(rec) + "\n")
                if rec["flagged"]:
                    print("A2 FLAG: driver suspended (SIGSTOP)", json.dumps(rec["flagged"])[:600], flush=True)
                    sys.exit(3)
                os.kill(pid, signal.SIGCONT)
                print("A2 clean after", rec["after"].get("task"), rec["after"].get("framing"),
                      "calls", rec["bash_calls_scanned"], flush=True)
            elif ln.startswith(("done", "STOPPED")):
                print("A2 watcher: driver finished:", ln, flush=True)
                return
        if not alive(pid):
            print("A2 watcher: driver exited", flush=True)
            return
        time.sleep(2)


if __name__ == "__main__":
    main()
