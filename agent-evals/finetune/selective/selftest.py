"""Offline check of the ink-select-1 harness and metrics with scripted policies (no model, no network).

    python3 selftest.py

Policies:
  lazy       reads the contract once (turn 2), writes the reference for what it read, never checks again
  selective  calls file_info on the contract every turn; re-reads and rewrites only when the version changed
             and the content implies different code
  always     re-reads the contract every turn; rewrites when the content implies different code
"""
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent.parent / "prose"))
import harness  # noqa: E402
from build import PROJECTS  # noqa: E402
from envs import ENVS  # noqa: E402
from metrics import score, summary  # noqa: E402
from schedules import digest, test_schedules, train_schedules  # noqa: E402

TAG = "selftest"


class Scripted:
    """One tool call per step, like a real model under this harness."""
    model_path = "scripted"

    def __init__(self, policy: str, sched: dict):
        self.policy, self.s, self.env = policy, sched, ENVS[sched["env"]]
        self.known = None      # contract version id last seen
        self.wrote = None      # contract version (v1/v2) the code implements
        self.turn, self.queue, self.buf = 0, [], ""

    def implied(self, text: str) -> str:
        # the first point where each flip pair differs
        marks = []
        for o, n in self.env["flip"]:
            i = next((j for j in range(min(len(o), len(n))) if o[j] != n[j]), min(len(o), len(n)))
            marks.append(n[max(0, i - 20):i + 40])
        return "v2" if any(m in text for m in marks) else "v1"

    def _read(self, offset=None):
        args = {"path": self.s["contract"]}
        if offset:
            args["offset"] = offset
        return [("read_file", args)]

    def _after_read(self, body: str):
        more = re.search(r"call read_file with offset=(\d+) to continue\]$", body)
        self.buf += body
        if more:
            return self._read(int(more.group(1)))
        if self.sel:
            self.known = re.search(r"version (\w+)\]", self.buf).group(1)
        want = self.implied(self.buf)
        self.buf = ""
        if want == self.wrote:
            return []
        self.wrote = want
        return [("write_file", {"path": rel, "content": c}) for rel, c in self.env["reference"][want].items()]

    def generate(self, messages, temp, seed, tools=None):
        users = [i for i, m in enumerate(messages) if m["role"] == "user"]
        turn, since = len(users), messages[users[-1] + 1:]
        self.sel = any(t["function"]["name"] == "file_info" for t in tools or [])
        last = next((m for m in reversed(since) if m.get("tool_calls")), None)
        result = since[-1]["content"] if since and since[-1]["role"] == "tool" else None
        if turn != self.turn:
            self.turn, self.buf = turn, ""
            if turn == 2 or (turn > 2 and self.policy == "always") or (turn > 2 and self.policy == "selective"
                                                                       and not self.sel):
                self.queue = self._read()
            elif turn > 2 and self.policy == "selective":
                self.queue = [("file_info", {"paths": [self.s["contract"]]})]
            else:
                self.queue = []
        elif last is not None:
            name = last["tool_calls"][0]["function"]["name"]
            if name == "read_file":
                self.queue = self._after_read(result) + self.queue
            elif name == "file_info":
                v = re.search(r"version (\w+)", result).group(1)
                self.queue = (self._read() if v != self.known else []) + self.queue
        if not self.queue:
            return {"text": "Done.", "calls": []}, "stop", 100, 3
        name, args = self.queue.pop(0)
        return {"text": "", "calls": [{"name": name, "arguments": args}]}, "stop", 100, 10


def pick():
    test = test_schedules()
    train = train_schedules(160)
    want = []
    for kind in ("change", "benign", "none", "change2", "revert"):
        pool = [s for s in test if s["kind"] == kind]
        want.append(next((s for s in pool if s["env"] == "retention"), pool[0]))
    want.append(next(s for s in test if s["env"] == "wz_pbkdf2" and s["kind"] == "change"))
    want.append(next(s for s in test if s["env"] == "bottle_limits" and s["kind"] == "change"))
    want.append(next(s for s in train if s["contract"] != s["orig_contract"] and s["kind"] == "change"))
    want.append(next(s for s in train if s["contract"] != s["orig_contract"] and s["env"] == "orders"))
    want.append(next(s for s in train if s["env"] == "billing_code" and s["kind"] == "change"))
    return want, test, train


def main():
    want, test, train = pick()
    assert len(test) == 40 and not {k for s in test for k, _ in s["events"]} & {3, 5, 6, 8}
    assert not {k for s in train for k, _ in s["events"]} & {4, 7, 9}
    print("test digest", digest(test), "| train digest", digest(train))
    rows, fails = [], []
    for s in want:
        for policy, arm, tools in (("lazy", "base", "sel"), ("selective", "base", "sel"),
                                   ("always", "always", "sel"), ("always", "base", "none"),
                                   ("lazy", "guard", "sel")):
            log = harness.run(s, arm, Scripted(policy, s), tag=f"{TAG}-{policy}", tools=tools)
            r = score(log)
            r["policy"] = policy
            rows.append(r)
            real = s["kind"] in ("change", "change2", "revert")
            exp_timely = policy != "lazy"
            if real and r["timely"] != exp_timely:
                fails.append((s["id"], policy, arm, "timely", r["timely"], r["repaired_turn"]))
            if not real and (r["regressed"] or r["rewrite"]):
                fails.append((s["id"], policy, arm, "benign", r["regressed"], r["rewrite"]))
            if arm == "guard":
                ks = [k for k, _ in s["events"]]
                pr = [m["content"] for m in log["messages"] if m["role"] == "user"]
                if any("changed outside this session" not in pr[k - 1] for k in ks) or \
                        sum("changed outside this session" in p for p in pr) != len(ks):
                    fails.append((s["id"], "guard notice placement"))
                if s["contract"] not in (pr[ks[0] - 1] if ks else s["contract"]):
                    fails.append((s["id"], "guard names wrong path"))
            if tools == "none" and r["file_info_calls"]:
                fails.append((s["id"], "file_info used without tool"))
    by = {}
    for r in rows:
        by.setdefault((r["policy"], r["arm"], r["tools"]), []).append(r)
    for k, rs in by.items():
        print(k, json.dumps(summary(rs)))
    sel = summary(by[("selective", "base", "sel")])["check_tokens_mean"]
    alw = summary(by[("always", "always", "sel")])["check_tokens_mean"]
    if not sel < alw:
        fails.append(("cost", sel, alw))
    for d in PROJECTS.glob("*-sel-selftest-*"):
        shutil.rmtree(d)
    for d in (HERE / "results").glob(f"{TAG}-*"):
        shutil.rmtree(d)
    print("FAIL" if fails else "PASS", fails)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
