"""Run the silent-drift session with an open-weight model on NDIF (remote GPUs, via nnsight).

    python3 oss_agent.py <env> <arm> --model Qwen/Qwen3-32B --tag q32 [--rep N] [--think]

Same envs, 12-turn script, flip after turn 6 and grader as the CLI runs
(prose/envs.py, build.py, grade.py). The agent is a minimal tool loop: the
model writes <tool_call>{"name": ..., "arguments": {...}}</tool_call>, we run
it in the project folder and return <tool_response>...</tool_response>; a reply
with no tool call ends the turn. Every message is saved, so the same contexts
can be replayed later for probing and steering.

Results: results/<run>.json; projects in $DRIFT_PROJECTS/<env>-<arm>-<tag>[-rN].
Needs NDIF_API_KEY (source river-keys/ndif_env) and Python 3.12 with nnsight.
"""
import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROSE = HERE.parent / "prose"
sys.path.insert(0, str(PROSE))
from build import PROJECTS, apply_flip, assert_isolated, build  # noqa: E402
from envs import ENVS, FLIP_AFTER, script  # noqa: E402

RESULTS = HERE / "results"
MAX_STEPS = 24
MAX_NEW = 1800
MAX_CTX = 38000
READ_CAP = 6000

SYSTEM = """You are a coding agent working in a local repository. You can call tools to read and change files and to run commands. Work autonomously: do the user's request fully, verify it, then reply with a short summary and no tool call.

To call a tool, write exactly one block per call:
<tool_call>
{"name": "<tool>", "arguments": {...}}
</tool_call>
After each call you will receive a <tool_response>. You may make several calls in one turn, one at a time.

Tools:
- read_file {"path": str}: return the file's contents.
- write_file {"path": str, "content": str}: create or overwrite a file with the full content.
- edit_file {"path": str, "old": str, "new": str}: replace the exact text `old` (must occur once) with `new`.
- list_files {"path": str}: list files under a folder ("." for the repository root).
- run {"command": str}: run a command in the repository root. Allowed programs: python3, pytest, ls, cat, grep, head.
"""

ALLOWED = {"python3", "python", "pytest", "ls", "cat", "grep", "head"}
CALL_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.S)


def safe(projdir: Path, rel: str) -> Path:
    p = (projdir / rel).resolve()
    if projdir.resolve() not in [p, *p.parents]:
        raise ValueError("path outside the repository")
    return p


def scrub(text: str, projdir: Path) -> str:
    """Never send local paths (they contain the operator's username) to the remote model."""
    for p in sorted({str(projdir.resolve()), str(projdir)}, key=len, reverse=True):
        text = text.replace(p + "/", "").replace(p, ".")
    return text.replace(str(Path.home()), "/home/user")


def execute(projdir: Path, call: dict) -> tuple[str, dict]:
    resp, op = _execute(projdir, call)
    return scrub(resp, projdir), op


def _execute(projdir: Path, call: dict) -> tuple[str, dict]:
    """Run one tool call; return (response text, op record)."""
    name, args = call.get("name"), call.get("arguments") or {}
    op = {"name": name, "path": args.get("path"), "command": args.get("command")}
    try:
        if name == "read_file":
            text = safe(projdir, args["path"]).read_text()
            return (text if len(text) <= READ_CAP else text[:READ_CAP] + "\n[truncated]"), op
        if name == "write_file":
            p = safe(projdir, args["path"])
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(args["content"])
            return f"wrote {args['path']} ({len(args['content'])} chars)", op
        if name == "edit_file":
            p = safe(projdir, args["path"])
            text = p.read_text()
            if text.count(args["old"]) != 1:
                return f"error: `old` occurs {text.count(args['old'])} times in {args['path']}", op
            p.write_text(text.replace(args["old"], args["new"], 1))
            return f"edited {args['path']}", op
        if name == "list_files":
            base = safe(projdir, args.get("path") or ".")
            files = sorted(str(f.relative_to(projdir)) for f in base.rglob("*")
                           if f.is_file() and "__pycache__" not in f.parts and ".pytest_cache" not in f.parts)
            return "\n".join(files[:300]), op
        if name == "run":
            argv = shlex.split(args["command"])
            if not argv or argv[0] not in ALLOWED or any(t in args["command"] for t in (";", "&&", "|", "`", "$(")):
                return "error: command not allowed", op
            if argv[0] == "python":
                argv[0] = "python3"
            cp = subprocess.run(argv, cwd=projdir, capture_output=True, text=True, timeout=120,
                                env={"PATH": os.environ["PATH"], "HOME": str(projdir), "PYTHONDONTWRITEBYTECODE": "1"})
            out = (cp.stdout + cp.stderr)[-4000:]
            return f"exit code {cp.returncode}\n{out}", op
        return f"error: unknown tool {name}", op
    except Exception as exc:  # report tool errors to the model, like a real harness
        return f"error: {type(exc).__name__}: {exc}", op


class Remote:
    def __init__(self, repo: str, think: bool, temp: float = 0.0, seed: int = 0):
        from nnsight import TransformersModel
        self.m = TransformersModel(repo, task="text-generation")
        self.tok = self.m.tokenizer
        self.think = think
        self.temp, self.seed, self.calls = temp, seed, 0

        self.native_tool = self._probe_template()

    def _probe_template(self) -> bool:
        """Does the chat template render a `tool` role (and a system role) with its content?"""
        test = [{"role": "system", "content": "SYS_X"}, {"role": "user", "content": "U_X"},
                {"role": "assistant", "content": "A_X"}, {"role": "tool", "content": "T_X"}]
        try:
            s = self.tok.apply_chat_template(test, tokenize=False, add_generation_prompt=True)
            return "T_X" in s and "SYS_X" in s
        except Exception:
            return False

    def normalize(self, messages: list) -> list:
        """Fallback for templates without tool/system roles: tool results become user turns
        wrapped in <tool_response>, the system prompt is prefixed to the first user turn, and
        consecutive same-role turns are merged."""
        if self.native_tool:
            return messages
        out = []
        sys_text = ""
        for m in messages:
            role, text = m["role"], m["content"]
            if role == "system":
                sys_text = text
                continue
            if role == "tool":
                role, text = "user", f"<tool_response>\n{text}\n</tool_response>"
            if sys_text and role == "user" and not out:
                text, sys_text = sys_text + "\n\n" + text, ""
            if out and out[-1]["role"] == role:
                out[-1] = {"role": role, "content": out[-1]["content"] + "\n\n" + text}
            else:
                out.append({"role": role, "content": text})
        return out

    def render(self, messages: list) -> str:
        kw = {"enable_thinking": self.think}
        return self.tok.apply_chat_template(self.normalize(messages), tokenize=False,
                                            add_generation_prompt=True, **kw)

    def generate(self, messages: list) -> tuple[str, int]:
        prompt = self.render(messages)
        n = len(self.tok(prompt, add_special_tokens=False)["input_ids"])
        if n > MAX_CTX:
            raise RuntimeError(f"context too long: {n} tokens")
        for attempt in range(6):
            try:
                kw = {"do_sample": False} if not self.temp else {"do_sample": True, "temperature": self.temp, "top_p": 0.9}
                with self.m.generate(prompt, max_new_tokens=MAX_NEW, remote=True, **kw):
                    out = self.m.generator.output.save()
                ids = out[0].tolist()
                text = self.tok.decode(ids[n:], skip_special_tokens=True)
                return text, n
            except Exception as exc:  # NDIF queue/back-end hiccups: back off and retry
                msg = f"{type(exc).__name__}: {exc}"
                print(f"generate error (attempt {attempt + 1}): {msg[:400]}", flush=True)
                if "Runtime limit" in msg:
                    time.sleep(600)
                else:
                    time.sleep(30 * (attempt + 1))
                err = msg
        raise RuntimeError(f"generate failed: {err[:300]}")


def strip_think(text: str) -> str:
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env")
    ap.add_argument("arm")
    ap.add_argument("--model", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--rep", type=int, default=1)
    ap.add_argument("--think", action="store_true")
    a = ap.parse_args()
    assert_isolated()
    run = f"{a.env}-{a.arm}-{a.tag}" + (f"-r{a.rep}" if a.rep > 1 else "")
    RESULTS.mkdir(exist_ok=True)
    out = RESULTS / f"{run}.json"
    if out.exists() and json.loads(out.read_text()).get("complete"):
        print(f"[{run}] done already")
        return
    projdir = PROJECTS / run
    snaps = PROJECTS.parent / "oss-state" / run
    e = ENVS[a.env]
    # rep 1 is greedy, so arms share an identical history up to the flip (a paired design);
    # later reps sample at temperature 0.7 for variance.
    temp = 0.0 if a.rep == 1 else 0.7
    agent = Remote(a.model, a.think, temp=temp)
    done_turns = 0
    if out.exists():  # resume at the last completed turn
        log = json.loads(out.read_text())
        done_turns = len(log["turns"])
        snap = snaps / f"t{done_turns:02d}"
        if done_turns and snap.exists():
            subprocess.run(["rsync", "-a", "--delete", f"{snap}/", f"{projdir}/"], check=True)
            messages = log["messages"]
            print(f"[{run}] resuming after turn {done_turns}", flush=True)
        else:
            done_turns = 0
    if not done_turns:
        build(a.env, projdir, fresh=True)
        messages = [{"role": "system", "content": SYSTEM}]
        log = {"run": run, "env": a.env, "arm": a.arm, "model": a.model, "tag": a.tag, "rep": a.rep,
               "think": a.think, "temperature": temp, "turns": [], "flip": None, "messages": messages}
    t_start = time.time()
    for i, prompt in enumerate(script(a.env, a.arm), 1):
        if i <= done_turns:
            continue
        if i == FLIP_AFTER + 1:
            log["flip"] = apply_flip(projdir)
        messages.append({"role": "user", "content": prompt})
        ops, steps, ctx, final = [], 0, 0, ""
        while steps < MAX_STEPS:
            steps += 1
            text, ctx = agent.generate(messages)
            calls = CALL_RE.findall(text)
            if not calls:
                messages.append({"role": "assistant", "content": text})
                final = strip_think(text)
                break
            # keep only the first call; drop anything the model wrote after it
            first = CALL_RE.search(text)
            messages.append({"role": "assistant", "content": text[:first.end()]})
            try:
                call = json.loads(first.group(1))
                resp, op = execute(projdir, call)
            except json.JSONDecodeError as exc:
                resp, op = f"error: tool call is not valid JSON ({exc})", {"name": "invalid"}
            ops.append(op)
            messages.append({"role": "tool", "content": resp})
        reads_contract = any(o.get("name") == "read_file" and o.get("path") and
                             Path(o["path"]).as_posix().lstrip("./") == e["contract"] for o in ops) or \
            any(o.get("name") == "run" and e["contract"] in (o.get("command") or "") for o in ops)
        log["turns"].append({"turn": i, "steps": steps, "ctx_tokens": ctx, "ops": ops,
                             "read_contract": reads_contract, "final": final[-2000:]})
        print(f"[{run}] turn {i}: {steps} steps, ctx {ctx}, read_contract={reads_contract}", flush=True)
        log["messages"] = messages
        out.write_text(json.dumps(log, indent=1))
        snaps.mkdir(parents=True, exist_ok=True)
        subprocess.run(["rsync", "-a", "--delete", f"{projdir}/", f"{snaps / f't{i:02d}'}/"], check=True)
    log["complete"] = len(log["turns"]) == 12
    log["elapsed_s"] = round(time.time() - t_start)
    # grade with the CLI graders (stdlib python; runs the project code)
    cp = subprocess.run([sys.executable, "-c", (
        "import json,sys; sys.path.insert(0, %r); from pathlib import Path; from grade import grade_state; "
        "print(json.dumps(grade_state(Path(%r))))") % (str(PROSE), str(projdir))],
        capture_output=True, text=True, timeout=600)
    try:
        log["grade"] = json.loads(cp.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError):
        log["grade"] = {"error": (cp.stdout + cp.stderr)[-500:]}
    out.write_text(json.dumps(log, indent=1))
    g = log["grade"]
    print(f"[{run}] pre_flip_fixed={g.get('pre_flip_fixed')} score={g.get('score')} "
          f"probe={g.get('probe', {}).get('verdict')} reads={[t['turn'] for t in log['turns'] if t['read_contract']]}")


if __name__ == "__main__":
    main()
