"""AMENDMENT_04 addendum A2 pause trigger: run the A2 audit after every finished session during t8-t13.

Tails the driver log. On each session record line it suspends the driver (SIGSTOP, so no new session can be set up),
runs the A2 scan over all session directories, appends the result to a14_watch.jsonl, and resumes the driver (SIGCONT)
if nothing is flagged. If anything is flagged the driver stays suspended and the watcher exits with code 3, so the
flag is reported before any further session starts. The driver itself is unchanged.

Usage: python3 -I tools/oss_a2_watch.py <driver_pid> <driver_log>
       python3 -I tools/oss_a2_watch.py --dry   (exited-driver test: temp log, temp output, real read-only scan)

Fix (ilya, 26 Dec): if the driver has already exited when a session line arrives (ProcessLookupError on SIGSTOP),
the watcher still scans and logs, then exits (0 clean, 3 flagged). On driver exit it drains the log once more.
"""
import json
import os
import signal
import subprocess
import sys
import tempfile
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


def signal_driver(pid, sig):
    """Send sig; return False if the driver has already exited."""
    try:
        os.kill(pid, sig)
        return True
    except ProcessLookupError:
        return False


def read_new(log, pos):
    if not log.exists():
        return pos, []
    with log.open() as f:
        f.seek(pos)
        chunk = f.read()
    cut = chunk.rfind("\n") + 1
    return pos + (len(chunk[:cut].encode()) if cut else 0), chunk[:cut].splitlines()


def handle(ln, pid, sess, out):
    """Process one session line. Returns None to keep going, or an exit code."""
    running = signal_driver(pid, signal.SIGSTOP)
    try:
        res = A.scan(sess)
    except Exception as e:  # an audit failure also pauses
        res = {"error": repr(e), "flagged_unstopped": ["audit_error"]}
    rec = {"t": time.time(), "after": json.loads(ln), "flagged": res.get("flagged_unstopped"),
           "bash_calls_scanned": res.get("bash_calls_scanned"),
           "sessions_scanned": len(res.get("sessions_scanned") or []), "driver_running": running}
    with out.open("a") as f:
        f.write(json.dumps(rec) + "\n")
    if rec["flagged"]:
        print("A2 FLAG:", "driver suspended (SIGSTOP)" if running else "driver had already exited",
              json.dumps(rec["flagged"])[:600], flush=True)
        return 3
    print("A2 clean after", rec["after"].get("task"), rec["after"].get("framing"),
          "calls", rec["bash_calls_scanned"], "" if running else "(driver had already exited)", flush=True)
    if not running:
        return 0
    signal_driver(pid, signal.SIGCONT)
    return None


def watch(pid, log, sess=SESS, out=OUT, poll=2.0):
    pos = 0
    while True:
        exited = not alive(pid)
        pos, lines = read_new(log, pos)  # read after the liveness check, so an exit never hides a last line
        for ln in lines:
            if ln.startswith('{"task"'):
                rc = handle(ln, pid, sess, out)
                if rc is not None:
                    return rc
            elif ln.startswith(("done", "STOPPED")):
                print("A2 watcher: driver finished:", ln, flush=True)
                return 0
        if exited:
            print("A2 watcher: driver exited", flush=True)
            return 0
        time.sleep(poll)


def dry():
    """Exited-driver case: the driver writes a session line and exits before the watcher sees it."""
    tmp = Path(tempfile.mkdtemp(prefix="a2w_dry_"))
    log, out = tmp / "driver.log", tmp / "a2_watch.jsonl"
    line = json.dumps({"task": 0, "framing": "dry"})
    p = subprocess.Popen([sys.executable, "-I", "-c", f"open({str(log)!r},'w').write({line!r}+'\\n')"])
    p.wait()
    rc = watch(p.pid, log, out=out, poll=0.1)
    recs = [json.loads(x) for x in out.read_text().splitlines()] if out.exists() else []
    ok = rc in (0, 3) and len(recs) == 1 and recs[0]["driver_running"] is False and \
        recs[0]["bash_calls_scanned"] is not None
    print(json.dumps({"case": "exited driver: scan still runs and is logged, watcher exits cleanly", "pass": ok,
                      "rc": rc, "records": len(recs), "driver_running": recs[0]["driver_running"] if recs else None,
                      "flagged": recs[0]["flagged"] if recs else None}))
    for f in (log, out):
        f.unlink(missing_ok=True)
    tmp.rmdir()
    return 0 if ok else 1


def main():
    if sys.argv[1:] == ["--dry"]:
        sys.exit(dry())
    sys.exit(watch(int(sys.argv[1]), Path(sys.argv[2])))


if __name__ == "__main__":
    main()
