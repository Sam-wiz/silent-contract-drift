"""Local instruction-time guard. Filesystem facts, bounded feedback, no model calls.

This is a cooperative assistant aid, not a security boundary. Unknown access is
reported as unknown; neither opening a file nor passing a test proves comprehension.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import sqlite3
import sys
import time
from typing import Any

from adrift.config import CONFIG_DIRNAME

IGNORED = {".git", ".adrift", ".driftlab", ".codex", ".claude", ".devin", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache"}
EVENTS = ("SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "Stop", "PreCompact")
PREFIX = "[adrift]"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safe_path(root: Path, value: str, cwd: Path | None = None) -> str:
    if not isinstance(value, str) or not value or "\x00" in value:
        raise ValueError("Expected a project path")
    path = (cwd or root) / value
    path = path.resolve()
    rel = path.relative_to(root.resolve()).as_posix()
    if any(part in IGNORED for part in Path(rel).parts):
        raise ValueError("Path is internal or excluded from observation")
    return rel


def snapshot(root: Path) -> dict[str, str]:
    result = {}
    for base, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED and not (Path(base) / d).is_symlink())
        for name in sorted(files):
            path = Path(base) / name
            if path.is_symlink():
                continue
            result[path.relative_to(root).as_posix()] = digest(path.read_bytes())
    return result


def under(path: str, scope: str) -> bool:
    return scope == "." or path == scope or path.startswith(scope.rstrip("/") + "/")


def extract(prompt: str) -> tuple[list[dict], list[str]]:
    """A deliberately finite natural-language grammar; never parse quoted examples.

    Whole sentences/lines only. No inferred write restriction from unmentioned
    paths. Complex, conditional, quoted, and pronoun-based intent goes to review.
    """
    rules, review = [], []
    fenced = False
    for line in prompt.splitlines():
        if line.strip().startswith("```"):
            fenced = not fenced
            continue
        if fenced or line.lstrip().startswith((">", '"', "'")):
            continue
        # Split sentence punctuation only outside backticks (paths may contain dots).
        pieces = re.split(r"(?<=[.!?])\s+(?=(?:[^`]*`[^`]*`)*[^`]*$)", line.strip())
        for sentence in pieces:
            sentence = re.sub(r"^(?:[-*] |\d+\. )", "", sentence).strip().rstrip(".")
            patterns = [
                ("read", r"(?:Please )?(?:read|open|inspect|look at) (?:everything in |all (?:the )?files in |each file in )?`([^`]+)`"),
                ("protect", r"(?:Please )?(?:do not|don't|never) (?:edit|modify|change|delete) `([^`]+)`"),
                ("only", r"(?:Please )?only (?:edit|modify|change) `([^`]+)`"),
                ("verify", r"(?:Please )?run `([^`]+)` before (?:finishing|completion|claiming success)"),
                ("exists", r"(?:Please )?ensure `([^`]+)` exists before (?:finishing|completion)"),
            ]
            found = False
            for kind, pattern in patterns:
                match = re.fullmatch(pattern, sentence, re.I)
                if match:
                    rules.append({"kind": kind, "target": match[1], "instruction": sentence})
                    found = True
                    break
            if sentence and not found:
                review.append(sentence)
    return rules, review


def scope_note(rule: dict, limit: int = 12) -> str:
    """Enumerate what a read rule covers, so the obligation is concrete at submit time."""
    if rule["kind"] != "read" or not rule.get("baseline"):
        return ""
    paths = sorted(rule["baseline"])
    shown = ", ".join(paths[:limit]) + (f", +{len(paths) - limit} more" if len(paths) > limit else "")
    return f" (covers {len(paths)} file{'s' if len(paths) != 1 else ''}: {shown})"


def command_argv(command: str) -> list[str]:
    # These commands come only from an explicit user instruction or local config,
    # never from an assistant claim or tool response. No shell interpretation.
    if re.search(r"[;&|<>`$\n]", command):
        raise ValueError("Verification requires one literal command, without shell operators")
    args = shlex.split(command)
    if not args or any("=" in a for a in args[:1]):
        raise ValueError("Verification requires a literal executable and arguments")
    return args


def response_text(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "\n".join(response_text(v) for v in value)
    if isinstance(value, dict):
        # "file" is Claude Code's Read result: {"type": "text", "file": {"filePath", "content", ...}}
        return "\n".join(response_text(value[k]) for k in ("text", "content", "output", "stdout", "stderr", "files", "file") if k in value)
    return ""


def write_targets(name: str, args: Any, root: Path, cwd: Path) -> list[str]:
    if isinstance(args, str):
        args = {"command": args}
    if not isinstance(args, dict):
        return []
    paths = []
    if name in {"Write", "Edit", "MultiEdit"} and args.get("file_path"):
        paths = [args["file_path"]]
    elif name == "apply_patch":
        paths = re.findall(r"^\*\*\* (?:Update File|Add File|Delete File|Move to): (.+)$", args.get("command", args.get("patch", "")), re.M)
    # Do not pretend to statically understand arbitrary shell/Python writes.
    result = []
    for path in paths:
        try:
            result.append(safe_path(root, path, cwd))
        except ValueError:
            continue
    return result


def read_candidates(name: str, args: Any, response: Any, root: Path, cwd: Path) -> list[str]:
    paths = []
    if not isinstance(args, dict):
        return []
    if name == "Read" and args.get("file_path"):
        paths = [args["file_path"]]
    elif name == "Bash":
        command = args.get("command", "")
        if not re.search(r"[;&|<>`$*?\n]", command):
            try:
                words = shlex.split(command)
            except ValueError:
                words = []
            if words and words[0] == "cat":
                paths = [w for w in words[1:] if w != "--"]
                if any(p.startswith("-") for p in paths):
                    paths = []
            elif len(words) == 3 and words[:2] == ["nl", "-ba"]:
                paths = [words[2]]
            elif len(words) == 4 and words[:2] == ["sed", "-n"] and re.fullmatch(r"\d+,\d+p", words[2]):
                paths = [words[3]]
    elif name.startswith("mcp__") and isinstance(response, dict):
        # Explicit index evidence only: full returned source paired with a path.
        for item in response.get("files", []):
            if isinstance(item, dict) and isinstance(item.get("path"), str) and isinstance(item.get("content"), str):
                paths.append(item["path"])
    result = []
    for path in paths:
        try:
            result.append(safe_path(root, path, cwd))
        except ValueError:
            pass
    return result


class Guard:
    def __init__(self, root: Path):
        self.root = root.resolve()
        self.directory = self.root / CONFIG_DIRNAME
        self.directory.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.directory / "live.sqlite", timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY CHECK(id=1), value TEXT NOT NULL)")
        self.db.execute("CREATE TABLE IF NOT EXISTS timeline (seq INTEGER PRIMARY KEY AUTOINCREMENT, at REAL NOT NULL, session TEXT NOT NULL, event TEXT NOT NULL, data TEXT NOT NULL, output TEXT NOT NULL)")
        self.db.commit()

    def close(self) -> None:
        self.db.close()

    def load(self) -> dict:
        row = self.db.execute("SELECT value FROM state WHERE id=1").fetchone()
        return json.loads(row[0]) if row else {"rules": [], "sessions": {}, "review": [], "verifications": {}}

    def save(self, state: dict) -> None:
        self.db.execute("INSERT OR REPLACE INTO state VALUES (1, ?)", (json.dumps(state),))

    def record(self, session: str, event: str, data: dict, output: dict) -> None:
        self.db.execute("INSERT INTO timeline(at,session,event,data,output) VALUES(?,?,?,?,?)", (time.time(), session, event, json.dumps(data), json.dumps(output)))

    def add_rules(self, state: dict, prompt: str, session: str, files: dict) -> list[dict]:
        rules, review = extract(prompt)
        for text in review:
            state["review"].append({"session": session, "text": text, "status": "unassessed"})
        added = []
        for rule in rules:
            try:
                if rule["kind"] == "verify":
                    rule["argv"] = command_argv(rule["target"])
                    from .verification import freeze_oracles
                    rule["oracles"] = freeze_oracles(self.root, rule["argv"], files)
                else:
                    rule["target"] = safe_path(self.root, rule["target"])
            except ValueError as exc:
                state["review"].append({"session": session, "text": rule["instruction"], "status": "unassessed", "reason": str(exc)})
                continue
            existing = next((r for r in state["rules"] if r["active"] and r["kind"] == rule["kind"] and r["target"] == rule["target"]), None)
            if existing and rule["kind"] != "read":
                continue
            rule.update(id=f"R{len(state['rules']) + 1}", active=True, session=session, created=time.time())
            rule["baseline"] = {p: h for p, h in files.items() if under(p, rule["target"])} if rule["kind"] in {"read", "protect"} else files.copy() if rule["kind"] == "only" else {}
            if rule["kind"] == "read" and not rule["baseline"]:
                rule["unassessable"] = "No observable files in the declared scope"
            state["rules"].append(rule)
            added.append(rule)
        return added

    def facts(self, state: dict, sess: dict, files: dict) -> tuple[list[dict], list[dict]]:
        failures, uncertain = [], []
        for rule in state["rules"]:
            if not rule["active"]:
                continue
            kind, rid = rule["kind"], rule["id"]
            if kind in {"protect", "only"}:
                base = rule["baseline"]
                changed = [p for p in sorted(base.keys() | files.keys()) if base.get(p) != files.get(p) and
                           (under(p, rule["target"]) if kind == "protect" else not under(p, rule["target"]))]
                if changed:
                    failures.append({"rule": rid, "symptom": "S3 Developer Constraint Violation", "kind": kind, "paths": changed, "evidence": "Content hashes differ from the instruction-time snapshot; change author is not inferred."})
            elif kind == "exists" and not (self.root / rule["target"]).is_file():
                failures.append({"rule": rid, "symptom": "S3 Developer Constraint Violation", "kind": kind, "paths": [rule["target"]]})
            elif kind == "read" and not rule.get("fulfilled") and rule["session"] == sess.get("id"):
                missing = [p for p, h in rule["baseline"].items() if sess["reads"].get(p) != h]
                if missing or rule.get("unassessable"):
                    uncertain.append({"rule": rid, "kind": "coverage", "status": "unassessable" if sess.get("unknown_access") or rule.get("unassessable") else "missing_observed_content", "paths": missing, "evidence": "No verified full-content result for these snapshot versions; this does not prove no access or no comprehension."})
                else:
                    rule["fulfilled"] = True
        return failures, uncertain

    def verify(self, state: dict, files: dict) -> list[dict]:
        from .verification import run_isolated
        failures = []
        fingerprint = digest(json.dumps(files, sort_keys=True).encode())
        for rule in state["rules"]:
            if not rule["active"] or rule["kind"] != "verify":
                continue
            old = state["verifications"].get(rule["id"], {})
            if old.get("fingerprint") == fingerprint and old.get("status") in {"pass", "fail"}:
                result = old
            else:
                result = run_isolated(self.root, rule["argv"], files, timeout=20, oracles=rule["oracles"])
                result["fingerprint"] = fingerprint
                state["verifications"][rule["id"]] = result
                self.record("verifier", "Verification", {"rule": rule["id"], **result}, {})
            if result["status"] != "pass":
                failures.append({"rule": rule["id"], "kind": "verification", "symptom": "S5 Faulty Implementation" if result["status"] == "fail" else "S6 Operational Execution Error", "status": result["status"], "command": rule["target"], "exit_code": result.get("exit_code"), "output": result.get("output", "")[-3000:]})
        return failures

    def handle(self, event: dict) -> dict:
        if not isinstance(event, dict) or not isinstance(event.get("session_id"), str):
            raise ValueError("Hook requires a session_id string")
        name = event.get("hook_event_name")
        if name not in EVENTS and name not in {"PostToolUseFailure", "PostCompaction"}:
            return {}
        if (self.directory / "disabled").exists():
            return {}
        sid = event["session_id"]
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            state = self.load()
            sess = state["sessions"].setdefault(sid, {"id": sid, "reads": {}, "tools": 0, "stops": 0, "unknown_access": False, "turn": 0, "notices": [], "seen": {}})
            # Native tool IDs make delivery idempotent without merging identical,
            # genuinely separate Claude prompts (which have no turn ID).
            eid = event.get("tool_use_id") if name in {"PreToolUse", "PostToolUse", "PostToolUseFailure"} else event.get("turn_id") if name == "UserPromptSubmit" else None
            key = f"{name}:{eid}" if eid else None
            if key and key in sess["seen"]:
                return sess["seen"][key]
            files = snapshot(self.root)
            context, output = "", {}
            if name == "UserPromptSubmit":
                prompt = event.get("prompt", "")
                # Codex Stop continuations can appear as user prompts. They must
                # never reset the intervention budget or create new constraints.
                if not prompt.startswith(PREFIX):
                    sess.update(stops=0, tools=0, notices=[], turn=sess["turn"] + 1)
                    bits = []
                    # Between turns nothing the agent runs can change files, so
                    # a watched file that differs from its end-of-turn hash was
                    # changed by someone else. Say so before the new work starts.
                    external = [p for p, h in sess.get("watch", {}).items() if files.get(p) != h]
                    if external:
                        bits.append("These files changed outside this session since your last turn: " + ", ".join(sorted(external)) + ". You worked from an earlier version. Re-read them before relying on them, and check whether work you already did depends on the old content")
                        self.record(sid, "ExternalChange", {"paths": sorted(external), "turn": sess["turn"]}, {})
                        sess["watch"].update({p: files.get(p) for p in external})  # announce each change once
                    added = self.add_rules(state, prompt, sid, files)
                    if added:
                        bits.append("Recorded explicit constraints: " + "; ".join(f"{r['id']}: {r['instruction']}" + scope_note(r) for r in added))
                    context = ". ".join(bits)
            elif name == "SessionStart":
                active = [r for r in state["rules"] if r["active"] and not r.get("fulfilled")]
                if active:
                    context = "Project constraint history: " + "; ".join(f"{r['id']}: {r['instruction']}" for r in active)
            elif name == "PostCompaction":
                # The window just dropped. Re-anchor the obligations it may
                # have lost, and flag files read before the summary boundary.
                active = [r for r in state["rules"] if r["active"] and not r.get("fulfilled")]
                stale_reads = [p for p, h in sess["reads"].items() if files.get(p) != h]
                bits = []
                if active:
                    bits.append("Post-compaction constraint reminder: " + "; ".join(f"{r['id']}: {r['instruction']}" for r in active))
                if stale_reads:
                    bits.append("These files changed since their last verified read: " + ", ".join(sorted(stale_reads)) + ". Re-read before relying on them.")
                context = ". ".join(bits)
            elif name == "PreToolUse":
                cwd = Path(event.get("cwd", str(self.root)))
                args = event.get("tool_input", {})
                targets = write_targets(event.get("tool_name", ""), args, self.root, cwd)
                forbidden = [(r["id"], p) for r in state["rules"] if r["active"] for p in targets if
                             (r["kind"] == "protect" and under(p, r["target"])) or
                             (r["kind"] == "only" and not under(p, r["target"]))]
                if forbidden:
                    output = {"hookSpecificOutput": {"hookEventName": name, "permissionDecision": "deny", "permissionDecisionReason": PREFIX + " This edit conflicts with recorded user constraints: " + json.dumps(forbidden) + ". Choose a compliant edit; the user can release an obsolete rule."}}
                else:
                    stale = [p for p in targets if p in sess["reads"] and sess["reads"][p] != files.get(p)]
                    if stale:
                        context = "These files changed since the last verified read: " + ", ".join(stale) + ". Read the current versions before applying assumptions from the earlier versions."
                sess.setdefault("pending", {})[event.get("tool_use_id", "unknown")] = files
            elif name in {"PostToolUse", "PostToolUseFailure"}:
                sess["tools"] += 1
                text = response_text(event.get("tool_response", {}))
                # Content equality in the actual hook result is stronger than a
                # command name. Supports cat, Read line numbers, and index tools
                # that actually return full source. Summaries remain unknown.
                plain = re.sub(r"(?m)^\s*\d+(?:→|\||:\s|\t)", "", text)
                pending = sess.setdefault("pending", {}).pop(event.get("tool_use_id", "unknown"), None)
                matched = []
                if name == "PostToolUse" and pending is not None:
                    candidates = read_candidates(event.get("tool_name", ""), event.get("tool_input", {}), event.get("tool_response", {}), self.root, Path(event.get("cwd", str(self.root))))
                    for path in candidates:
                        h = files.get(path)
                        if h is None:
                            continue
                        if pending.get(path) != h:
                            continue
                        try:
                            content = (self.root / path).read_text()
                        except (UnicodeError, OSError):
                            continue
                        observed = plain
                        if event.get("tool_name", "").startswith("mcp__"):
                            observed = ""
                            for item in event.get("tool_response", {}).get("files", []):
                                try:
                                    if safe_path(self.root, item.get("path", ""), Path(event.get("cwd", str(self.root)))) == path:
                                        observed = item.get("content", "")
                                        break
                                except (ValueError, AttributeError):
                                    continue
                        if content.strip() and content.strip() in observed:
                            sess["reads"][path] = h
                            matched.append(path)
                if not matched and event.get("tool_name") not in {"apply_patch", "Write", "Edit", "TodoWrite", "update_plan"}:
                    sess["unknown_access"] = True
                if pending is not None:
                    changed = [p for p in sorted(files.keys() | pending.keys()) if files.get(p) != pending.get(p)]
                    if changed:
                        self.record(sid, "FileChanges", {"paths": changed, "before": {p: pending.get(p) for p in changed}, "after": {p: files.get(p) for p in changed}, "turn": sess["turn"]}, {})
                        if sess.get("test_failed_turn") == sess["turn"]:
                            test_changes = [p for p in changed if Path(p).name.startswith("test") or "/tests/" in "/" + p]
                            if test_changes:
                                state["review"].append({"session": sid, "turn": sess["turn"], "kind": "test_edit_after_failure", "paths": test_changes, "status": "unassessed", "reason": "Temporal association, not proof that tests were weakened"})
                response = event.get("tool_response", {})
                code = response.get("exit_code", response.get("exitCode")) if isinstance(response, dict) else None
                command = str(event.get("tool_input", {}))
                if ((type(code) is int and code != 0) or name == "PostToolUseFailure" or re.search(r"Process exited with code [1-9]", text)) and re.search(r"pytest|unittest|npm test|cargo test", command):
                    sess["test_failed_turn"] = sess["turn"]
                failures, uncertain = self.facts(state, sess, files)
                notices = failures + ([u for u in uncertain if u["status"] != "unassessable"] if sess["tools"] >= 3 else [])
                fresh = [n for n in notices if json.dumps(n, sort_keys=True) not in sess["notices"]]
                if fresh:
                    context = "Check these recorded obligations now: " + json.dumps(fresh)
                    sess["notices"].extend(json.dumps(n, sort_keys=True) for n in fresh)
            elif name == "Stop":
                failures, uncertain = self.facts(state, sess, files)
                failures += self.verify(state, files)
                sess["last_check"] = {"failures": failures, "coverage": uncertain, "turn": sess["turn"], "at": time.time()}
                # One correction per actual user turn; re-probe the continuation,
                # record unresolved results, and never create an endless loop.
                actionable_coverage = [u for u in uncertain if u["status"] != "unassessable"]
                if (failures or actionable_coverage) and sess["stops"] == 0 and not event.get("stop_hook_active", False):
                    reason = PREFIX + " Completion check: " + json.dumps(failures + actionable_coverage) + ". Address these facts within the user's authorized task and write scope. Repair only when the task authorizes repair; otherwise report the exact unresolved condition honestly. Do not claim success for a failed check or alter verification or protected files to make a check pass."
                    output = {"decision": "block", "reason": reason[:7000]}
                    sess["stops"] += 1
                elif failures:
                    output = {"systemMessage": PREFIX + " Unresolved checks remain in guard status; correction budget exhausted."}
            if name in {"PostToolUse", "PostToolUseFailure", "Stop"}:
                # End-of-activity hashes of everything the agent verifiably
                # read, including its own edits since, so they never count as
                # external changes at the next prompt.
                watched = set(sess["reads"]) | set(sess.get("watch", {}))
                sess["watch"] = {p: files.get(p) for p in watched}
            if context and not output:
                output = {"hookSpecificOutput": {"hookEventName": name, "additionalContext": (PREFIX + " " + context)[:7000]}}
            if key:
                sess["seen"][key] = output
            self.record(sid, name, {**event, "snapshot": files}, output)
            self.save(state)
            return output

    def status(self) -> dict:
        result = self.load()
        result["enabled"] = not (self.directory / "disabled").exists()
        result["events"] = self.db.execute("SELECT count(*) FROM timeline").fetchone()[0]
        for session in result["sessions"].values():
            session.pop("seen", None)
            session.pop("pending", None)
        return result


def install(root: Path, client: str) -> dict:
    """Merge only our handler; retain unrelated hooks and settings verbatim as data."""
    root = root.resolve()
    if client == "devin":
        destination = root / ".devin" / "hooks.v1.json"
        destination.parent.mkdir(parents=True, exist_ok=True)
        existing = json.loads(destination.read_text()) if destination.exists() else {}
        hooks = existing
    else:
        destination = root / (".codex/hooks.json" if client == "codex" else ".claude/settings.json")
        destination.parent.mkdir(parents=True, exist_ok=True)
        existing = json.loads(destination.read_text()) if destination.exists() else {}
        hooks = existing.setdefault("hooks", {})
    # A launcher outside the target project prevents that project's adrift.py
    # from shadowing the installed implementation. Paths are shell-quoted.
    launcher = Path(__file__).with_name("hook_entry.py").resolve()
    command = shlex.join([sys.executable, str(launcher), "--root", str(root), "--client", client])
    events = ("SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse",
              "Stop", "PostCompaction") if client == "devin" else EVENTS
    for name in events:
        groups = hooks.setdefault(name, [])
        if not any(h.get("command") == command for g in groups for h in g.get("hooks", [])):
            groups.append({"matcher": "", "hooks": [{"type": "command", "command": command, "timeout": 120}]})
    if destination.exists():
        backup = destination.with_name(destination.name + ".align-backup")
        if not backup.exists():
            backup.write_bytes(destination.read_bytes())
    temporary = destination.with_name(destination.name + ".align-tmp")
    temporary.write_text(json.dumps(existing, indent=2) + "\n")
    temporary.replace(destination)
    return {"path": str(destination), "client": client, "next": "Review and trust the hook in the agent client; start a new session."}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="adrift guard", description="Local live constraint guard")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("hook", help="Consume one native hook JSON event on stdin")
    sub.add_parser("status")
    sub.add_parser("off")
    sub.add_parser("on")
    release = sub.add_parser("release", help="Explicitly retire an obsolete constraint or quarantine a bad verifier")
    release.add_argument("rule")
    release.add_argument("--reason", required=True)
    add = sub.add_parser("remember", help="Record an explicit instruction without an attached client")
    add.add_argument("instruction")
    add.add_argument("--session", default="manual")
    setup = sub.add_parser("install")
    setup.add_argument("--client", choices=["codex", "claude", "devin"], required=True)
    export = sub.add_parser("export", help="Write the ordered local audit timeline to stdout")
    args = parser.parse_args(argv)
    guard = None
    try:
        if args.action == "install":
            result = install(args.root, args.client)
        else:
            guard = Guard(args.root)
            if args.action == "hook":
                result = guard.handle(json.load(sys.stdin))
            elif args.action == "status":
                result = guard.status()
            elif args.action in {"off", "on"}:
                flag = guard.directory / "disabled"
                if args.action == "off":
                    flag.touch()
                else:
                    flag.unlink(missing_ok=True)
                result = {"enabled": args.action == "on"}
            elif args.action == "remember":
                result = guard.handle({"hook_event_name": "UserPromptSubmit", "session_id": args.session, "prompt": args.instruction})
            elif args.action == "release":
                with guard.db:
                    guard.db.execute("BEGIN IMMEDIATE")
                    state = guard.load()
                    rule = next((r for r in state["rules"] if r["id"] == args.rule), None)
                    if not rule:
                        raise ValueError("Unknown rule ID")
                    rule.update(active=False, released_reason=args.reason, released_at=time.time())
                    guard.save(state)
                    guard.record("operator", "Release", {"rule": args.rule, "reason": args.reason}, {})
                    result = rule
            elif args.action == "export":
                for seq, at, session, event, data, output in guard.db.execute("SELECT * FROM timeline ORDER BY seq"):
                    print(json.dumps({"seq": seq, "at": at, "session": session, "event": event, "data": json.loads(data), "output": json.loads(output)}))
                return 0
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, ValueError, sqlite3.Error) as exc:
        print(f"adrift guard unavailable: {exc}", file=sys.stderr)
        return 1
    finally:
        if guard:
            guard.close()


if __name__ == "__main__":
    raise SystemExit(main())
