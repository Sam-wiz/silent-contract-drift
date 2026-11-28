"""Absolute-path native hook launcher, usable from a checkout or installed wheel.

Handles the per-client wire format. Claude Code and Codex emit the shape the
guard speaks natively; Devin CLI payloads are translated in and out.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from adrift.guard import Guard

DEVIN_TOOLS = {
    "read": "Read", "write": "Write", "edit": "Edit", "apply_patch": "apply_patch",
    "exec": "Bash", "grep": "Grep", "glob": "Glob", "find_file_by_name": "Glob",
    "notebook_edit": "Edit", "todo_write": "TodoWrite",
}


def devin_in(event: dict) -> dict:
    """Normalise a Devin hook payload to the shape Guard.handle expects."""
    e = dict(event)
    name = e.get("hook_event_name", "")
    e["tool_name"] = DEVIN_TOOLS.get(e.get("tool_name", ""), e.get("tool_name", ""))
    resp = e.get("tool_response")
    if isinstance(resp, dict) and ("output" in resp or "success" in resp):
        e["tool_response"] = str(resp.get("output") or resp.get("error") or "")
    if e.get("prompt_id"):
        e.setdefault("turn_id", e["prompt_id"])
    if name in {"PreToolUse", "PostToolUse"} and not e.get("tool_use_id"):
        key = json.dumps(e.get("tool_input", {}), sort_keys=True)
        e["tool_use_id"] = "{}:{}:{}".format(
            e.get("prompt_id", ""), e.get("tool_name", ""),
            hashlib.sha1(key.encode()).hexdigest()[:10])
    if not e.get("cwd"):
        e["cwd"] = os.environ.get("DEVIN_PROJECT_DIR", str(Path.cwd()))
    return e


def devin_out(output: dict, event_name: str) -> dict:
    """Translate guard output to Devin's hook output contract."""
    if not output:
        return {}
    hso = output.get("hookSpecificOutput") or {}
    if hso.get("permissionDecision") == "deny":
        return {"decision": "block",
                "reason": hso.get("permissionDecisionReason", "denied")}
    if "systemMessage" in output:
        return {"hookSpecificOutput": {"hookEventName": event_name,
                                       "additionalContext": output["systemMessage"]}}
    return output


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path)
    p.add_argument("--client", default="claude", choices=["claude", "codex", "devin"])
    args = p.parse_args()
    event = json.load(sys.stdin)
    if args.root:
        root = args.root
    else:  # no --root: anchor at the nearest project marker
        cwd = Path(event.get("cwd", str(Path.cwd()))).resolve()
        root = next((p for p in (cwd, *cwd.parents)
                     if (p / ".adrift").exists() or (p / ".driftlab").exists() or (p / ".git").exists()), cwd)
    if args.client == "devin":
        event = devin_in(event)
    guard = Guard(root)
    try:
        output = guard.handle(event)
    finally:
        guard.close()
    if args.client == "devin":
        output = devin_out(output, event.get("hook_event_name", ""))
    print(json.dumps(output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
