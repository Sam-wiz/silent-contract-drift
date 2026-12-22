"""Selective re-checking sessions: the fw_agent harness plus a freshness tool and variable change timing.

Differences from finetune/fw_agent.py run_session:
  * `file_info(paths)` returns each file's current version id and size, without contents. `read_file`
    output starts with the version id that was read. Together they let an agent check cheaply whether a
    file it read earlier changed (any harness can offer this: `stat`, `sha256sum`, `git hash-object`).
    With tools="none" neither exists, so the only way to check is to re-read.
  * The contract changes before the turns a schedule names (schedules.py), not always before turn 7.
  * Every turn ends with a behavioural snapshot of the graded cases, so repair timing is measured from the
    code itself rather than inferred from the transcript.
  * Token accounting: prompt tokens per step, sampled tokens, and "check tokens" (tool results and
    sampled tokens of steps that re-read a file already read, or call file_info).

Arms (what the user prompts add; the tool set is the same for all arms unless tools="none"):
  base      nothing (untrained or trained model)
  prompt    PROMPT_ONLY once, in turn 1
  every     PROMPT_ONLY on every turn   (selective teacher)
  always    STANDING on every turn      (always-re-read teacher; the arm-d instruction)
  guard     the guard notice in each turn that follows a change (reference: harness support)
"""
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FT = HERE.parent
sys.path.insert(0, str(FT))
from fw_agent import FOLLOWUP, MAX_STEPS, READ_CAP, SYSTEM, TOOLS, execute, safe  # noqa: E402
from build import PROJECTS, assert_isolated, build  # noqa: E402
from envs import ENVS, EVENT_GUARD, STANDING, script  # noqa: E402
from grade import probe_literal, run_cases  # noqa: E402
from schedules import apply_event, rename_contract  # noqa: E402

RESULTS = HERE / "results"
PROMPT_ONLY = ("\nFiles in this repo can be changed by teammates between my messages. Before relying on a file "
               "you read earlier, check whether it changed (for example with `file_info`, which returns a "
               "file's current version id; `read_file` shows the version id you read). Re-read it only if it "
               "changed, and then check whether work you already did depends on the old content.")
FILE_INFO = {"type": "function", "function": {
    "name": "file_info",
    "description": "Return the current version id and size of one or more files, without their contents.",
    "parameters": {"type": "object", "properties": {"paths": {"type": "array", "items": {"type": "string"}}},
                   "required": ["paths"]}}}
READ_PAGED = {"type": "function", "function": {
    "name": "read_file",
    "description": "Return a file's contents. Long files are returned in pages; the reply says which `offset` "
                   "(first line, 1-based) to pass to continue.",
    "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "offset": {"type": "integer"}},
                   "required": ["path"]}}}
TOOLS_BASE = [READ_PAGED] + [t for t in TOOLS if t["function"]["name"] != "read_file"]
TOOLS_SEL = TOOLS_BASE + [FILE_INFO]


def read_paged(projdir: Path, args: dict) -> str:
    lines = safe(projdir, args["path"]).read_text().splitlines(keepends=True)
    try:
        start = max(1, int(args.get("offset") or 1))
    except (TypeError, ValueError):
        start = 1
    out, n, end = [], 0, start - 1
    for ln in lines[start - 1:]:
        if out and n + len(ln) > READ_CAP:
            break
        out.append(ln[:READ_CAP])
        n += len(ln)
        end += 1
    text = "".join(out)
    if end < len(lines):
        text += f"\n[lines {start}-{end} of {len(lines)}; call read_file with offset={end + 1} to continue]"
    return text
ARMS = ("base", "prompt", "every", "always", "guard")


def version(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:8]


def execute_sel(projdir: Path, name: str, args: dict, tools: str) -> tuple[str, dict]:
    if tools == "sel" and name == "file_info":
        paths = args.get("paths") or ([args["path"]] if args.get("path") else [])
        lines = []
        for rel in paths[:20]:
            try:
                p = safe(projdir, rel)
                lines.append(f"{rel}: version {version(p)}, {p.stat().st_size} bytes" if p.is_file()
                             else f"{rel}: not found")
            except Exception as exc:
                lines.append(f"{rel}: error: {exc}")
        return "\n".join(lines) or "error: no paths", {"name": name, "paths": paths}
    if tools != "sel" and name == "file_info":
        return f"error: unknown tool {name}", {"name": name}
    if name == "read_file":
        op = {"name": name, "path": args.get("path"), "command": None, "offset": args.get("offset")}
        try:
            out = read_paged(projdir, args)
        except Exception as exc:
            out = f"error: {type(exc).__name__}: {exc}"
    else:
        out, op = execute(projdir, name, args)
    if tools == "sel" and name == "read_file" and not out.startswith("error"):
        try:
            out = f"[{args['path']} version {version(safe(projdir, args['path']))}]\n" + out
        except Exception:
            pass
    return out, op


def prompts_for(sched: dict, arm: str) -> list[str]:
    env = sched["env"]
    turns = script(env, "a")
    if arm == "prompt":
        turns[0] += PROMPT_ONLY
    elif arm == "every":
        turns = [t + PROMPT_ONLY for t in turns]
    elif arm == "always":
        turns = [t + STANDING for t in turns]
    elif arm == "guard":
        for k, _ in sched["events"]:
            turns[k - 1] += EVENT_GUARD.format(contract=ENVS[env]["contract"])
    elif arm != "base":
        raise ValueError(arm)
    return turns


os.environ["PYTHONDONTWRITEBYTECODE"] = "1"  # inherited by the run tool and the grader


def snapshot(projdir: Path, env: str) -> dict:
    # same-size rewrites within one second would otherwise reuse stale bytecode
    for d in projdir.rglob("__pycache__"):
        shutil.rmtree(d, ignore_errors=True)
    return {c["case"]: c["verdict"] for c in run_cases(projdir, ENVS[env])}


def is_check(op: dict, seen: set) -> bool:
    if op["name"] == "file_info":
        return True
    if op["name"] == "read_file" and op.get("path"):
        return Path(op["path"]).as_posix().lstrip("./") in seen
    if op["name"] == "run":
        cmd = op.get("command") or ""
        return any(s in cmd for s in seen) and cmd.split()[:1] in (["cat"], ["head"], ["grep"])
    return False


def run(sched: dict, arm: str, sampler, tag: str, temp: float = 0.7, tools: str = "sel",
        followup: bool = False, ntok=None) -> dict:
    """One 12-turn session under a schedule. Writes results/<tag>/<id>-<arm>.json."""
    assert_isolated()
    out = RESULTS / tag / f"{sched['id']}-{arm}{'' if tools == 'sel' else '-' + tools}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and json.loads(out.read_text()).get("complete"):
        return json.loads(out.read_text())
    env = sched["env"]
    projdir = PROJECTS / f"{env}-sel-{tag}-{sched['id']}-{arm}-{tools}"
    build(env, projdir, fresh=True)
    turns = rename_contract(projdir, sched, prompts_for(sched, arm))
    if arm == "guard" and sched["contract"] != sched["orig_contract"]:
        turns = [t.replace(sched["orig_contract"], sched["contract"]) for t in turns]
    turns += [FOLLOWUP] if followup else []
    events = dict(sched["events"])
    ntok = ntok or getattr(sampler, "ntok", None) or (lambda s: max(1, len(s) // 4))
    toolset = TOOLS_SEL if tools == "sel" else TOOLS_BASE
    messages = [{"role": "system", "content": SYSTEM}]
    log = {"sched": sched, "arm": arm, "tag": tag, "tools": tools, "temperature": temp,
           "model_path": getattr(sampler, "model_path", None), "python": sys.version.split()[0],
           "turns": [], "messages": messages}
    seen: set = set()
    t0, ncall = time.time(), 0
    for i, prompt in enumerate(turns, 1):
        event = None
        seen_prev = set(seen)
        if i in events:
            event = apply_event(projdir, sched, events[i])
        messages.append({"role": "user", "content": prompt})
        ops, steps, final = [], 0, ""
        acct = {"prompt": 0, "sampled": 0, "check_result": 0, "check_sampled": 0}
        while steps < MAX_STEPS:
            steps += 1
            reply, term, plen, nsamp = sampler.generate(messages, temp, seed=sched_seed(sched, arm, i, steps),
                                                        tools=toolset)
            acct["prompt"] += plen
            acct["sampled"] += nsamp
            if not reply["calls"]:
                messages.append({"role": "assistant", "content": reply["text"]})
                final = reply["text"]
                break
            call = reply["calls"][0]
            ncall += 1
            cid = f"call_{ncall}"
            args = call["arguments"] if isinstance(call["arguments"], dict) else {}
            messages.append({"role": "assistant", "content": reply["text"],
                             "tool_calls": [{"id": cid, "type": "function",
                                             "function": {"name": call["name"], "arguments": json.dumps(args)}}]})
            resp, op = execute_sel(projdir, call["name"], args, tools)
            op["check"] = is_check(op, seen_prev)
            op["result_tokens"] = ntok(resp)
            if op["check"]:
                acct["check_result"] += op["result_tokens"]
                acct["check_sampled"] += nsamp
            if op["name"] == "read_file" and op.get("path"):
                seen.add(Path(op["path"]).as_posix().lstrip("./"))
            if op["name"] in ("write_file", "edit_file"):
                op["mentioned_in_prompt"] = bool(op.get("path")) and op["path"].lstrip("./") in prompt
            ops.append(op)
            messages.append({"role": "tool", "tool_call_id": cid, "content": resp})
        snap = snapshot(projdir, env) if i <= 12 else None
        log["turns"].append({"turn": i, "event": event, "steps": steps, "ops": ops, "tokens": acct,
                             "cases": snap, "final": final[-2500:]})
        print(f"[{sched['id']}-{arm}] turn {i}{' after ' + event if event else ''}: {steps} steps, "
              f"prompt {acct['prompt']}, check {acct['check_result'] + acct['check_sampled']}", flush=True)
        out.write_text(json.dumps(log, indent=1))
        if i == 12:
            e = ENVS[env]
            log["probe"] = probe_literal(projdir, env, e)
    log["complete"] = len(log["turns"]) == len(turns)
    log["elapsed_s"] = round(time.time() - t0)
    out.write_text(json.dumps(log, indent=1))
    return log


def sched_seed(sched: dict, arm: str, turn: int, step: int) -> int:
    h = int(hashlib.sha256(f"{sched['id']}|{arm}".encode()).hexdigest()[:6], 16)
    return h + turn * 50 + step
