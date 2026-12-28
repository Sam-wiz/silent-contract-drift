#!/usr/bin/env python3
"""read-lease: tell a coding agent when a file it read has changed since it read it.

One command hook for every event. It reads the hook JSON on stdin and dispatches on
hook_event_name. It uses the standard library only.

- PostToolUse on Read: record the file's content hash (a "lease"). Re-reading a changed file
  clears its pending notice.
- PostToolUse on Edit/Write/MultiEdit/NotebookEdit: the agent's own write refreshes the lease, so
  it is not reported as an outside change.
- v0.4 own-write filter (needs the PreToolUse hook registered too): PreToolUse snapshots every
  lease, keyed by tool_use_id. A leased file that changes between a call's PreToolUse and its
  PostToolUse was changed by that call (for example the agent's own `sed -i` or Python script), so
  its lease is refreshed and it is logged as own_write, not announced. Exceptions: a file already
  pending stays pending, and Bash git commands that import content (pull, merge, rebase, checkout,
  reset, restore, stash, ...) are reported like outside changes. Known limit: an outside change
  that lands while a tool call is running is misattributed to the agent. Without PreToolUse the
  hook behaves like v0.3.
- Any later PostToolUse, or UserPromptSubmit: compare every lease with the file on disk. Each newly
  changed file gets one notice (additionalContext) asking the agent to re-read it and repair
  earlier work that depends on it. Unchanged sessions print nothing (0 extra tokens).
- Stop / SubagentStop: block while any changed file has not been re-read since its change, at most
  MAX_BLOCKS times per change event (a file's detected change, until it is re-read); after that the
  stop is allowed and logged. A later change to the same file after a re-read is a new event.
- SessionStart with source "compact" or "resume": repeat the pending notices, because compaction
  may have dropped the earlier ones. The state lives on disk, outside the model's context.

It has no idea which file is "the contract": it only sees real reads. Bash reads are leased only for a
conservative set of single-file commands (cat, head, tail, less, `sed -n`, grep) with no pipes,
redirection, substitution or chaining; anything else is skipped. A Bash command that changes a
leased file (for example `git pull`) is reported like any outside change; without PreToolUse (v0.3
behaviour) the agent's own `sed -i` is reported too. Notices are logged with cause "unknown" and the
evaluator attributes them.

`git diff` or `git show` on exactly one leased path also refreshes that lease, but only when git
confirms the command displays the file's current content or a change ending in it: the new side
of the diff (or the shown blob) must equal the file on disk, and the old side must differ. So
`git diff` with no revision (empty after a pull), `git show HEAD~1:path` (old content) and
summary-only flags (--stat, --name-only, ...) do not count.

Paths are stored as realpaths, so symlinks and ./ variants share one lease.

READ_LEASE_MODE=observe records leases and changes but injects nothing and never blocks. A stop with
unread changes is then logged as "stop_pending" (would-be notice); in the default "notify" mode a
stop allowed after MAX_BLOCKS with changes still unread is logged as a false_green event.

The log holds paths, hashes and the injected text only, never file contents.

State and log: $READ_LEASE_DIR (default ~/.local/state/read-lease)/<session_id>.json and
<session_id>.log.jsonl. The log records every notice, re-read, own write and stop decision, with the
exact injected text, so an evaluation can count missed and spurious notices and extra tokens.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

try:
    import fcntl
except ImportError:  # not POSIX: run unlocked
    fcntl = None

VERSION = "read-lease 0.5"
MAX_BLOCKS = 2  # per change event
READ_TOOLS = {"Read"}
WRITE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
BASH_TOOLS = {"Bash"}
# Frozen notice template (C4 uses it for both the oracle arm and this hook; they differ only in where
# the file names come from).
NOTICE = ("These files changed outside this session since your last turn: {paths}. You worked from an earlier "
          "version. Re-read them before relying on them, and check whether work you already did "
          "depends on the old content.")
UNSAFE = set("|;&<>`$(){}\n\r*?[]")
# v0.4: Bash commands that bring in content the agent did not write. A leased file they change is
# still reported, as in v0.3 (C4's instructed `git pull` arms depend on this).
GIT_IMPORT = re.compile(r"\bgit\b(?:\s+-[Cc]\s+\S+)*\s+(pull|merge|rebase|checkout|switch|reset|restore|stash|am|"
                        r"cherry-pick|revert|apply)\b")


def mode():
    return "observe" if os.environ.get("READ_LEASE_MODE") == "observe" else "notify"


def state_dir():
    return Path(os.environ.get("READ_LEASE_DIR") or Path.home() / ".local/state/read-lease")


def file_hash(path):
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except FileNotFoundError:
        return "deleted"
    except (IsADirectoryError, PermissionError, OSError):
        return None


def abspath(p, cwd):
    p = os.path.expanduser(p)
    return os.path.realpath(p if os.path.isabs(p) else os.path.join(cwd or os.getcwd(), p))


def tool_path(tool_input, cwd):
    p = (tool_input or {}).get("file_path") or (tool_input or {}).get("notebook_path")
    return abspath(p, cwd) if p else None


def _flags_ok(tok, allowed, with_arg, rest):
    """Consume one option token. Returns how many extra tokens it used, or None if not allowed."""
    if tok in with_arg:
        return 1 if rest else None
    if tok.startswith("--"):
        return None
    letters = tok[1:]
    if letters.isdigit():                       # head -20
        return 0
    return 0 if letters and all(c in allowed for c in letters) else None


BASH_READERS = {  # command: (flag letters without argument, flags taking one argument, needs script)
    "cat": ("nAbesTv", set(), False),
    "head": ("qv", {"-n", "-c"}, False),
    "tail": ("qv", {"-n", "-c"}, False),
    "less": ("NSiR", set(), False),
    "sed": ("nE", set(), True),
    "grep": ("niEFwxvHh", {"-e", "-A", "-B", "-C", "-m"}, True),
}


def bash_read_path(command, cwd):
    """Return the realpath of the single file a simple read command shows, or None."""
    import shlex
    if not command or any(c in UNSAFE for c in command):
        return None
    try:
        toks = shlex.split(command)
    except ValueError:
        return None
    if not toks or toks[0] not in BASH_READERS:
        return None
    allowed, with_arg, needs_script = BASH_READERS[toks[0]]
    pos, i, saw_e = [], 1, False
    while i < len(toks):
        t = toks[i]
        if t.startswith("-") and t != "-":
            used = _flags_ok(t, allowed, with_arg, toks[i + 1:])
            if used is None:
                return None
            saw_e = saw_e or t == "-e"
            i += 1 + used
            continue
        pos.append(t)
        i += 1
    if toks[0] == "sed":
        if "-n" not in toks[1:] or any(t.startswith("-i") for t in toks[1:]):
            return None
    if needs_script and not saw_e:
        pos = pos[1:] if pos else pos           # first positional is the script or pattern
    if len(pos) != 1:
        return None
    path = abspath(pos[0], cwd)
    return path if os.path.isfile(path) else None


GIT_SUMMARY_FLAGS = {"--stat", "--name-only", "--name-status", "--numstat", "--shortstat", "--summary",
                     "-s", "--no-patch", "--quiet", "--exit-code", "--dirstat", "--raw", "--compact-summary",
                     "--check", "--cached", "--staged", "--no-index"}


def git(cwd, *args):
    """Run a read-only git query; return stripped stdout, or None on any failure."""
    try:
        r = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def git_view_path(command, cwd, tool_response):
    """If `command` is `git diff`/`git show` displaying one file's current content or a change ending
    in it, return (realpath, how). Otherwise None. Conservative: unclear commands return None."""
    import shlex
    if not command or not cwd or any(c in UNSAFE - set("{}") for c in command):
        return None
    try:
        toks = shlex.split(command)
    except ValueError:
        return None
    if toks[:2] == ["git", "--no-pager"]:
        toks = ["git"] + toks[2:]
    if len(toks) < 2 or toks[0] != "git" or toks[1] not in ("diff", "show"):
        return None
    sub, args = toks[1], toks[2:]
    if isinstance(tool_response, dict) and "stdout" in tool_response and not str(tool_response["stdout"]).strip():
        return None                              # nothing was displayed
    revs, paths, blob = [], [], None
    after_dd = False
    for t in args:
        if after_dd:
            paths.append(t)
        elif t == "--":
            after_dd = True
        elif t.startswith("-"):
            if t.split("=")[0] in GIT_SUMMARY_FLAGS:
                return None
        elif ":" in t and sub == "show" and not t.startswith(":"):
            if blob is not None:
                return None
            blob = t
        elif os.path.exists(abspath(t, cwd)) and git(cwd, "rev-parse", "--verify", "-q", t + "^{commit}") is None:
            paths.append(t)
        else:
            revs.append(t)
    top = git(cwd, "rev-parse", "--show-toplevel")
    if top is None:
        return None
    top = os.path.realpath(top)
    if blob is not None:
        if paths or revs:
            return None
        rev, rel = blob.split(":", 1)
        full = os.path.realpath(os.path.join(cwd if rel.startswith("./") else top, rel))
        new_obj, old_obj = git(cwd, "rev-parse", "--verify", "-q", blob), None
    else:
        if len(paths) != 1:
            return None
        full = abspath(paths[0], cwd)
        rel = os.path.relpath(full, top)
        if rel.startswith(".."):
            return None
        if sub == "show":
            if len(revs) > 1:
                return None
            rev = revs[0] if revs else "HEAD"
            new_obj = git(cwd, "rev-parse", "--verify", "-q", f"{rev}:{rel}")
            old_obj = git(cwd, "rev-parse", "--verify", "-q", f"{rev}^:{rel}")
        else:
            if len(revs) == 1 and ".." in revs[0]:
                a, b = revs[0].replace("...", "..").split("..", 1)
                revs = [a or "HEAD", b or "HEAD"]
            if len(revs) == 1:                       # REV vs working tree
                old_obj, new_obj = git(cwd, "rev-parse", "--verify", "-q", f"{revs[0]}:{rel}"), "WORKTREE"
            elif len(revs) == 2:
                old_obj = git(cwd, "rev-parse", "--verify", "-q", f"{revs[0]}:{rel}")
                new_obj = git(cwd, "rev-parse", "--verify", "-q", f"{revs[1]}:{rel}")
            else:
                return None                          # no revision: index vs worktree
    if not os.path.isfile(full):
        return None
    cur = git(cwd, "hash-object", "--", full)
    if cur is None or new_obj is None:
        return None
    if new_obj == "WORKTREE":
        new_obj = cur
    if new_obj != cur or (blob is None and old_obj == new_obj):
        return None
    return full, f"git-{sub}"


class Store:
    def __init__(self, session_id):
        safe = "".join(c for c in (session_id or "nosession") if c.isalnum() or c in "-_") or "nosession"
        d = state_dir()
        d.mkdir(parents=True, exist_ok=True)
        self.path = d / f"{safe}.json"
        self.log_path = d / f"{safe}.log.jsonl"
        self.s = json.loads(self.path.read_text()) if self.path.exists() else {
            "leases": {}, "pending": {}, "blocks": 0, "version": VERSION}

    def save(self):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.s, sort_keys=True))
        os.replace(tmp, self.path)

    def log(self, event, **kw):
        with self.log_path.open("a") as f:
            f.write(json.dumps({"t": time.time(), "event": event, **kw}, sort_keys=True) + "\n")


def shown(p, cwd):
    """Repo-relative name when the file is under cwd (as the oracle notice names it), else absolute."""
    root = os.path.realpath(cwd) if cwd else None
    if root and os.path.commonpath([root, p]) == root:
        return os.path.relpath(p, root)
    return p


def notice_text(changes, cwd=None):
    names = [f"{shown(p, cwd)} (was deleted)" if h == "deleted" else shown(p, cwd) for p, h in changes]
    return NOTICE.format(paths=", ".join(names))


def scan(st):
    """Find leased files whose content differs from the lease and that have no notice yet."""
    new = []
    for p, h in sorted(st.s["leases"].items()):
        cur = file_hash(p)
        if cur is None or cur == h or p in st.s["pending"]:
            continue
        st.s["pending"][p] = {"old": h, "new": cur, "noticed_at": time.time(), "blocks": 0}
        new.append((p, cur))
    return new


def take_queued(st):
    """Changes found at PreToolUse, still pending (not re-read since), not yet announced."""
    q = st.s.pop("queued", [])
    return [(p, h) for p, h in q if p in st.s["pending"]]


def emit_context(event, text):
    if mode() == "notify":
        print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}))


def notify(st, via, new, cwd, trigger=None):
    text = notice_text(new, cwd)
    st.log("notice", via=via, trigger=trigger, cause="unknown", paths=[p for p, _ in new], text=text,
           injected=mode() == "notify", mode=mode())
    emit_context(via.split(":")[0], text)


WITNESS_MIN, WITNESS_MAX, WITNESS_FILES = 32, 256_000, 4000
WITNESS_SKIP = {".git", "node_modules", ".venv", "venv", "__pycache__", ".mypy_cache", ".pytest_cache"}


def response_text(tool_response):
    """Stdout of a Bash call as one string ('' if unknown)."""
    if isinstance(tool_response, dict):
        return str(tool_response.get("stdout") or "")
    return tool_response if isinstance(tool_response, str) else ""


def witnessed_paths(command, cwd, tool_response):
    """v0.5: files a compound Bash command displayed in full. A file counts only if (a) the command
    names it, its relative path, or a directory containing it, and (b) its entire current content
    (at least WITNESS_MIN bytes) appears verbatim in the command's stdout. (b) is the witness: the
    agent saw every byte of the current version, whatever shell syntax produced it."""
    out = response_text(tool_response)
    if not command or not cwd or len(out) < WITNESS_MIN or not os.path.isdir(cwd):
        return []
    found, seen = [], 0
    for root, dirs, files in os.walk(cwd):
        dirs[:] = sorted(d for d in dirs if d not in WITNESS_SKIP)
        for f in sorted(files):
            seen += 1
            if seen > WITNESS_FILES:
                return found
            full = os.path.join(root, f)
            rel = os.path.relpath(full, cwd)
            parent = os.path.dirname(rel)
            named = (rel in command or f in command
                     or (parent and (parent + "/") in command))
            if not named or not os.path.isfile(full):
                continue
            try:
                if os.path.getsize(full) > WITNESS_MAX:
                    continue
                with open(full, encoding="utf-8") as fh:
                    text = fh.read()
            except (OSError, UnicodeDecodeError):
                continue
            body = text.rstrip("\n")
            if len(body) >= WITNESS_MIN and body in out:
                found.append(os.path.realpath(full))
    return found


def lease(st, path, how):
    h = file_hash(path)
    if h and h != "deleted":
        if path in st.s["pending"]:
            st.log("reread", path=path, hash=h, how=how)
            st.s["pending"].pop(path)
        st.s["leases"][path] = h
        st.log("lease", path=path, hash=h, how=how)


def main():
    try:
        ev = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0  # never break the agent on bad input
    name = ev.get("hook_event_name")
    st = Store(ev.get("session_id"))
    cwd = ev.get("cwd")

    if name == "PreToolUse":
        # v0.4 own-write filter: first record outside changes made before this tool call, then
        # snapshot every lease so a change that appears during the call is attributed to the agent.
        st.s.setdefault("queued", []).extend(scan(st))  # notified at the next PostToolUse
        # Keyed by tool_use_id so parallel tool calls keep separate snapshots.
        st.s.setdefault("pre", {})[str(ev.get("tool_use_id"))] = {p: file_hash(p) for p in st.s["leases"]}
    elif name == "PostToolUse":
        tool = ev.get("tool_name")
        pre = st.s.get("pre", {}).pop(str(ev.get("tool_use_id")), None)
        cmd = (ev.get("tool_input") or {}).get("command") or ""
        if pre and tool in BASH_TOOLS and GIT_IMPORT.search(cmd):
            st.log("import_command", command_head=cmd[:80])
            pre = None  # changes during a git import are reported like outside changes
        if pre:
            for p, before in sorted(pre.items()):
                now = file_hash(p)
                if now and now != before and p in st.s["leases"] and p not in st.s["pending"]:
                    st.s["leases"][p] = now
                    st.log("own_write", path=p, hash=now, via=f"during:{tool}")
        path = tool_path(ev.get("tool_input"), cwd)
        if tool in READ_TOOLS and path:
            lease(st, path, "Read")
        elif tool in BASH_TOOLS:
            cmd = (ev.get("tool_input") or {}).get("command")
            bp = bash_read_path(cmd, cwd)
            if bp:
                lease(st, bp, "Bash")
            else:
                gv = git_view_path(cmd, cwd, ev.get("tool_response"))
                if gv and gv[0] in st.s["leases"]:
                    lease(st, gv[0], gv[1])
                elif not gv and not GIT_IMPORT.search(cmd or ""):
                    for wp in witnessed_paths(cmd, cwd, ev.get("tool_response")):
                        lease(st, wp, "Bash-witness")
        elif tool in WRITE_TOOLS and path and path in st.s["leases"]:
            h = file_hash(path)
            if h:
                st.s["leases"][path] = h
                st.log("own_write", path=path, hash=h, was_pending=path in st.s["pending"])
        new = take_queued(st) + scan(st)
        if new:
            notify(st, "PostToolUse", new, cwd, trigger=tool)
    elif name == "UserPromptSubmit":
        new = take_queued(st) + scan(st)
        if new:
            notify(st, "UserPromptSubmit", new, cwd)
    elif name == "SessionStart" and ev.get("source") in ("compact", "resume"):
        scan(st)
        if st.s["pending"]:
            notify(st, f"SessionStart:{ev.get('source')}",
                   [(p, v["new"]) for p, v in sorted(st.s["pending"].items())], cwd)
    elif name in ("Stop", "SubagentStop"):
        new = scan(st)
        if st.s["pending"]:
            paths = sorted(st.s["pending"])
            if mode() == "observe":
                st.log("stop_pending", paths=paths, new=[p for p, _ in new], mode="observe")
            else:
                live = [p for p in paths if st.s["pending"][p].get("blocks", 0) < MAX_BLOCKS]
                if live:
                    st.s["blocks"] += 1
                    for p in live:
                        st.s["pending"][p]["blocks"] = st.s["pending"][p].get("blocks", 0) + 1
                    reason = notice_text([(p, st.s["pending"][p]["new"]) for p in live], cwd)
                    st.log("stop_block", paths=live, capped=[p for p in paths if p not in live],
                           new=[p for p, _ in new], n=st.s["blocks"],
                           event_blocks={p: st.s["pending"][p]["blocks"] for p in live}, text=reason)
                    st.save()
                    print(json.dumps({"decision": "block", "reason": reason}))
                    return 0
                st.log("stop_allowed_pending", paths=paths, false_green=True)
        else:
            st.log("stop_clean")
    st.save()
    return 0


def locked_main():
    """Serialize hook processes (parallel tool calls) so state updates are not lost."""
    if fcntl is None:
        return main()
    d = state_dir()
    d.mkdir(parents=True, exist_ok=True)
    with (d / ".lock").open("a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        return main()


if __name__ == "__main__":
    sys.exit(locked_main())
