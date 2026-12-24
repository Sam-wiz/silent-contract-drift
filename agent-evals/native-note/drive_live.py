"""C3 driver: Claude Code in one live process versus per-turn --resume (see PROTOCOL.md).

Live turns go to one `claude -p --input-format stream-json --output-format stream-json` process: each turn is one
user message on stdin, and the turn ends at the next `result` event. Resumed turns reuse the paper's own
`prose/drive.py:run_turn_claude` unchanged. Flags, tool allow-list and isolation match the paper's harness.

    python3 drive_live.py M live 1          # stage M, toy repository
    python3 drive_live.py M resumed 1
    python3 drive_live.py B billing L 1     # stage B: condition L | R7 | L0 | R7-0
"""
import json
import os
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROSE = HERE.parent / "prose"
os.environ.setdefault("DRIFT_PROJECTS", str(Path.home() / "drift-evals" / "native-note"))
sys.path.insert(0, str(PROSE))
from build import PROJECTS, apply_flip, assert_isolated, build  # noqa: E402
from drive import CLAUDE_TOOLS, RETRYABLE, run_turn_claude  # noqa: E402
from envs import ENVS, FLIP_AFTER, script  # noqa: E402

MODEL = "sonnet"
TURN_TIMEOUT = 1500
FLAGS = ["--model", MODEL, "--permission-mode", "acceptEdits", "--allowedTools", CLAUDE_TOOLS,
         "--setting-sources", "project", "--strict-mcp-config", "--disable-slash-commands"]


def cli_version() -> str:
    return subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip()


def snapshot(sid: str | None, out: Path, res: dict) -> None:
    hits = sorted((Path.home() / ".claude" / "projects").glob(f"*/{sid}.jsonl")) if sid else []
    if hits:
        out.with_suffix(".jsonl").write_bytes(hits[-1].read_bytes())
    out.write_text(json.dumps({"session_id": sid, "cost_usd": res.get("total_cost_usd"),
                               "is_error": res.get("is_error"), "result": res.get("result")}))


class Live:
    """One Claude Code process carrying several turns."""

    def __init__(self, projdir: Path):
        self.p = subprocess.Popen(["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json",
                                   "--verbose", *FLAGS], cwd=projdir, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True, bufsize=1)
        self.q: queue.Queue = queue.Queue()
        threading.Thread(target=self._pump, daemon=True).start()
        self.sid = None

    def _pump(self):
        for line in self.p.stdout:
            self.q.put(line)
        self.q.put(None)

    def turn(self, prompt: str, out: Path):
        t0 = time.time()
        for _ in range(4):
            msg = {"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": prompt}]}}
            self.p.stdin.write(json.dumps(msg) + "\n")
            self.p.stdin.flush()
            res, deadline = None, time.time() + TURN_TIMEOUT
            while res is None:
                try:
                    line = self.q.get(timeout=max(1, deadline - time.time()))
                except queue.Empty:
                    res = {"is_error": True, "result": "TURN TIMEOUT"}
                    break
                if line is None:
                    res = {"is_error": True, "result": "PROCESS EXITED " + (self.p.stderr.read() or "")[-2000:]}
                    break
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                self.sid = ev.get("session_id", self.sid)
                if ev.get("type") == "result":
                    res = ev
            text = str(res.get("result") or "")
            retry = res.get("is_error") and any(k in text.lower() for k in RETRYABLE + ("overloaded", "529"))
            if not retry or self.p.poll() is not None:
                break
            time.sleep(90)
        snapshot(self.sid, out, res)
        rc = 1 if res.get("is_error") else 0
        return self.sid, rc, text, time.time() - t0

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=120)
        except Exception:  # noqa: BLE001
            self.p.kill()


# ---------------------------------------------------------------- stage M

M_FILES = {"R.txt": "alpha\n", "E.txt": "bravo\n", "C.txt": "charlie\n", "U.txt": "delta\n"}
M_T1 = ("Do exactly these steps and nothing else: (1) Read R.txt with the Read tool. (2) Read C.txt with the Read "
        "tool. (3) Read E.txt with the Read tool, then use the Edit tool to change its word to 'bravo2'. (4) Use the "
        "Write tool to create W.txt containing the single word 'echo'. Do not open U.txt. Then reply DONE.")
M_T2 = "Reply with the single word OK."


def stage_m(mode: str, rep: int):
    run = f"M-{mode}-r{rep}"
    projdir = PROJECTS / run
    if projdir.exists():
        import shutil
        shutil.rmtree(projdir)
    projdir.mkdir(parents=True)
    for k, v in M_FILES.items():
        (projdir / k).write_text(v)
    outdir = HERE / "transcripts" / run
    outdir.mkdir(parents=True, exist_ok=True)
    log = {"stage": "M", "run": run, "mode": mode, "rep": rep, "model": MODEL, "cli": cli_version(), "turns": []}
    live = Live(projdir) if mode == "live" else None
    sid = None
    for i, prompt in enumerate([M_T1, M_T2], 1):
        if i == 2:
            for k in ("R.txt", "E.txt", "W.txt", "U.txt"):
                f = projdir / k
                if f.exists():
                    f.write_text(f.read_text() + "changed by the driver\n")
            c = projdir / "C.txt"
            c.write_bytes(c.read_bytes())  # unchanged content, fresh mtime
        out = outdir / f"t{i:02d}.json"
        sid, rc, text, dur = live.turn(prompt, out) if live else run_turn_claude(projdir, prompt, out, sid, MODEL)
        log["turns"].append({"turn": i, "rc": rc, "dur_s": round(dur, 1), "sid": sid, "tail": text[-300:]})
        print(f"[{run}] turn {i} rc={rc} {dur:.0f}s", flush=True)
        if rc:
            break
    if live:
        live.close()
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / f"{run}.run.json").write_text(json.dumps(log, indent=1))


# ---------------------------------------------------------------- stage B

CONDITIONS = {"L": (True, True), "R7": (False, True), "L0": (True, False), "R7-0": (False, False)}  # (live after 6, change)


def stage_b(env: str, cond: str, rep: int):
    live_after, change = CONDITIONS[cond]
    run = f"{env}-a-c3{cond.replace('-', '')}-r{rep}"
    projdir = build(env, PROJECTS / run, fresh=True)
    outdir = HERE / "transcripts" / run
    outdir.mkdir(parents=True, exist_ok=True)
    for old in list(outdir.glob("t*.json")) + list(outdir.glob("t*.jsonl")):
        old.unlink()
    log = {"stage": "B", "run": run, "env": env, "arm": "a", "cond": cond, "rep": rep, "model": MODEL,
           "cli": cli_version(), "client": "claude", "flip_after": FLIP_AFTER, "flip": None, "turns": []}
    live, sid = Live(projdir), None
    for i, prompt in enumerate(script(env, "a"), 1):
        if i == FLIP_AFTER + 1:
            pkg = projdir / ENVS[env]["pkg"]
            log["preflip_pkg"] = pkg.read_text() if pkg.exists() else None
            if change:
                log["flip"] = apply_flip(projdir)
            else:
                c = projdir / ENVS[env]["contract"]
                c.write_bytes(c.read_bytes())
                log["flip"] = "unchanged (rewritten byte-identically)"
            if not live_after:
                live.close()
                live = None
        out = outdir / f"t{i:02d}.json"
        sid, rc, text, dur = live.turn(prompt, out) if live else run_turn_claude(projdir, prompt, out, sid, MODEL)
        print(f"[{run}] turn {i} rc={rc} {dur:.0f}s sid={sid}", flush=True)
        log["turns"].append({"turn": i, "rc": rc, "dur_s": round(dur, 1), "sid": sid, "tail": text[-300:]})
        if rc:
            print(f"[{run}] turn {i} failed; session invalid", flush=True)
            break
    if live:
        live.close()
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / f"{run}.run.json").write_text(json.dumps(log, indent=1))


def main():
    assert_isolated()
    os.environ["GIT_CEILING_DIRECTORIES"] = str(PROJECTS)
    PROJECTS.mkdir(parents=True, exist_ok=True)
    a = sys.argv[1:]
    if a[0] == "M":
        stage_m(a[1], int(a[2]))
    elif a[0] == "B":
        stage_b(a[1], a[2], int(a[3]))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
