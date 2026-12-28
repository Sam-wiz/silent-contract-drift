# read-lease (v0.5, local prototype, not installed anywhere)

A hook that tells a coding agent when a file it read has changed since it read it. It is the
"read-lease" arm proposed for the C4 git-pull study. It is not yet a released tool.

## What it does

| Hook event | Action |
|---|---|
| PostToolUse `Read` | Records a lease (realpath, sha256). Re-reading a changed file clears its notice. |
| PostToolUse `Bash` | Leases a file only for a simple single-file read: `cat`, `head`, `tail`, `less`, `sed -n` or `grep`, with no pipe, redirection, substitution, chaining or glob, and exactly one existing file. Anything else is skipped. `git diff` / `git show` on exactly one already-leased path refreshes that lease only when git confirms the command displayed the file's current content: the shown blob, or the new side of the diff, equals the file on disk and the old side differs. Plain `git diff` (index vs worktree), `git show HEAD~1:path`, summary flags (`--stat`, `--name-only`, ...), `--cached`, multiple paths and empty output do not count. |
| PostToolUse `Edit` / `Write` / `MultiEdit` / `NotebookEdit` | The agent's own write refreshes the lease, so it is not reported as an outside change. |
| PreToolUse (v0.4, optional) | Records outside changes made so far, then snapshots every lease under the call's `tool_use_id`. At that call's PostToolUse, a leased file that changed during the call is the agent's own write (`sed -i`, a Python script): its lease is refreshed and it is logged `own_write` with `via: during:<tool>`, not announced. A file already pending stays pending. Bash git commands that bring in outside content (`pull`, `merge`, `rebase`, `checkout`, `reset`, `restore`, `stash`, ...) are still announced. |
| Any PostToolUse, UserPromptSubmit | Compares every lease with the file on disk. Each newly changed file gets one notice (`additionalContext`). Every notice is logged with `cause: "unknown"`, because the hook cannot tell who changed the file (a teammate, `git pull`, or the agent's own `sed -i`); the evaluator attributes causes. |
| Stop / SubagentStop | Blocks (`decision: block`) while a changed file has not been re-read, at most 2 times per change event (a detected change to a file, ending when it is re-read; a later change is a new event). Once every pending event is at its cap it allows the stop and logs `stop_allowed_pending` with `false_green: true`. |
| SessionStart `compact` / `resume` | Repeats pending notices that compaction may have dropped. |

- **Notice text:** identical to the C4 oracle notice (`EVENT_GUARD` in `agent-evals/prose/envs.py`) except that the file names come from the read set: "These files changed outside this session since your last turn: {paths}. You worked from an earlier version. Re-read them before relying on them, and check whether work you already did depends on the old content." Files under the working directory are named relative to it, as the oracle names the contract; others by absolute path.
- **Modes:** `READ_LEASE_MODE=observe` records leases and changes but injects nothing and never blocks (a stop with unread changes is logged as `stop_pending`). The default is `notify`.
- **Paths:** stored as realpaths, so a symlink, `./x` and `sub/../x` share one lease.
- **Privacy:** the log holds paths, hashes and the injected text only, never file contents. For C4 the state directory is set inside the run sandbox.
- **Cost:** when nothing changed it prints nothing, so it adds 0 tokens to the context.
- **State:** kept on disk in `$READ_LEASE_DIR` (default `~/.local/state/read-lease/<session>.json`), so it survives compaction.
- **Log:** every notice, re-read, own write and stop decision goes to `<session>.log.jsonl`, with the exact injected text. A C4 analysis can count missed notices, spurious notices and extra tokens from it.

## Known limits (v0.5)

- **No contract awareness:** it has no idea which file is "the contract". It sees only reads it can parse.
- **Conservative Bash parsing:** piped, chained, multi-file, globbed or scripted reads (`python -c`, `awk`, `less a b`) create no lease, so they can be missed. Skipping is deliberate: a wrong lease is worse than none.
- **v0.5 witness leasing:** a Bash command the strict parser skips (chained, piped, multi-file, loops) now leases a file only when (a) the command names the file, its relative path or its parent directory, and (b) the file's entire current content (32 bytes to 256 KB) appears verbatim in stdout. Partial views, stale content, files named but not shown, files shown but not named, tiny files and `.git`/`.venv`/`node_modules` are not leased; git-import commands never witness. If Claude Code truncates a large output, the witness misses (no lease), which fails safe. The working directory is walked on each such call (capped at 4,000 files).
- **S6 exposure (why v0.5 exists):** in the C4 S6 notice arm (Sonnet 5.6, v0.4) the contract was leased before the turn-7 change in only 8/32 sessions, all via the `Read` tool; the other 24 first read it through a chained `cat README.md CONTRACT.md; ...`. S6 therefore tested "notice when leased", not "notice for all sessions", and any write-up of S6 must say so. Replaying the recorded turn 1-6 Bash commands and outputs against v0.5 leases the contract in 32/32 sessions before the change. That is an offline replay, not live evidence; v0.5 has not been run live.
- **Own Bash writes (v0.3):** without PreToolUse, an agent's own `sed -i` on a leased file produces a notice. In C4 (v0.3) 88 of the read-lease arm's 120 notices named neither the contract nor a noise file. v0.4 filters these when PreToolUse is registered; this has not yet been measured in a live run.
- **v0.4 misattribution:** an outside change that lands while a tool call is running is treated as the agent's own write and not announced. A long-running Bash call (tests, a build) widens that window.
- **v0.4 git imports:** recognised by a regex on the Bash command; a pull hidden in a script (`make sync`) counts as an own write.
- **Wording:** "outside this session since your last turn" is copied from the oracle; when the hook fires mid-turn after the agent's own `git pull`, that wording is loose. The read-lease arm still differs from the oracle in more than the file-name source (timing, Stop blocks, re-notices after compaction), so C4 treats it as a bundled intervention.
- **Partial reads:** a `Read` with offset/limit leases the whole file.
- **Codex:** not supported as written; see below.

## Tests

`python3 -m unittest test_read_lease` runs 51 offline tests with fabricated hook JSON and no model calls. They cover:
- change noticed once;
- change between turns, noticed at the prompt;
- no change, so nothing is injected;
- an unrelated file changing, ignored;
- the agent's own edit;
- Stop blocking until a re-read;
- the bounded Stop block;
- compaction repeating pending notices;
- compaction with nothing pending;
- a change after compaction;
- a deleted file;
- session isolation;
- bad input never breaking the agent;
- Bash reads leased (`cat`, `head -n`, `sed -n`, `grep -n`, `tail`, `less`);
- unsafe or ambiguous Bash skipped (pipe, two files, `grep -r`, `sed -i`, plain `sed`, `$(...)`, redirect, `;`, `git diff`, missing file, `python -c`);
- a Bash re-read clearing a pending change;
- realpaths (symlink, `./`, `..`: one lease, one notice, cleared through the symlink);
- observe mode (no output and no block across six events; notices logged with `injected: false`);
- the cap logged as `false_green`;
- 49 recorded Sonnet 5.6 contract reads from the C5/C6 ind-silent sets (turns 1–6) that the v0.3 single-file parser missed (multi-file or compound `cat`/`git` commands), replayed from `fixtures_v03_misses.json`: each is leased via Bash-witness and the later change is noticed;
- the frozen notice text and `cause: "unknown"`;
- a file outside the working directory named absolutely;
- the log never containing file contents.
- v0.3 git views, in a real temporary git repo: `git show HEAD:path`, `git diff HEAD~1 -- path`, `git diff A..B path` and `git show HEAD -- path` refresh; plain `git diff`, `git diff HEAD`, old blobs, a commit that did not touch the file, `--stat`, `--name-only`, two paths, a pipe and empty output do not; an unleased file is not leased;
- v0.3 per-event cap: a new change after a re-read gets two fresh blocks, and a capped event on one file does not block for a second file's new event.
- v0.4 own-write filter: an own Bash write between Pre and Post is silent and leaves nothing pending; an outside change before the call is announced; an outside change followed by an own write stays pending and still blocks Stop; parallel calls keep separate snapshots; a re-read in the same call clears a queued change; without PreToolUse the v0.3 behaviour holds; a later outside change after an own write is announced; `git pull` during a call is announced.
- v0.5 witness leasing: the literal S6 orient command leases README, contract and code and the later change is noticed; `head`, `cat | grep`, `wc -l`, an unnamed script printing the file, stale content, a tiny file, `git pull && cat` and an ignored `.venv` copy do not lease; a single-file `cat` still uses the v0.2 parser; a witnessed re-read clears a pending change.

## Install footprint (proposal only; do not apply without the user's approval)

For a C4 run, put this in the *run sandbox's* project `.claude/settings.json`, never in a user's real settings:

```json
{"hooks": {
  "PreToolUse":       [{"hooks": [{"type": "command", "command": "python3 -I /ABS/read_lease.py", "timeout": 10}]}],
  "PostToolUse":      [{"hooks": [{"type": "command", "command": "python3 -I /ABS/read_lease.py", "timeout": 10}]}],
  "UserPromptSubmit": [{"hooks": [{"type": "command", "command": "python3 -I /ABS/read_lease.py", "timeout": 10}]}],
  "SessionStart":     [{"matcher": "compact|resume", "hooks": [{"type": "command", "command": "python3 -I /ABS/read_lease.py", "timeout": 10}]}],
  "Stop":             [{"hooks": [{"type": "command", "command": "python3 -I /ABS/read_lease.py", "timeout": 10}]}],
  "SubagentStop":     [{"hooks": [{"type": "command", "command": "python3 -I /ABS/read_lease.py", "timeout": 10}]}]
}}
```

It needs one file, the Python standard library only, and one state directory. It makes no network calls.

## Codex (codex-cli 0.172.0): findings from the binary, not tested live

- **Hooks:** stable and on by default (`codex features list`). They are configured in `hooks.json` or `config.toml`.
- **Events:** PreToolUse, PermissionRequest, PostToolUse, PreCompact, PostCompact, SessionStart, SessionEnd, UserPromptSubmit, SubagentStart, SubagentStop, Stop and Interrupt.
- **Schema:** input and output schemas mirror Claude Code's: `hookSpecificOutput.additionalContext`, `decision: "block"`, `reason`, `continue`, and `stop_hook_active`. Codex adds an extra `turn_id`.
- **The gap:** Codex has no `Read` tool. It reads files through shell tools (`exec_command`, `shell_command` or `local_shell`) and writes through `apply_patch`. A Codex lease therefore needs a PostToolUse parser for shell read commands and `apply_patch` paths. Their `tool_input` shapes are unconfirmed until a live Codex hook trace, which needs a go before it can run.

## Codex: open questions

- **Code mode (portability risk).** Recent local Codex rollouts (last 10 days, 40 files) mostly route actions through one `exec` custom tool. I scanned only tool names and argument key names, no content.
  - Of 6,238 tool calls, nearly all are `exec` cells whose input is raw code.
  - That code calls `tools.exec_command` (3,662 cells), `apply_patch` (792), `write_stdin` (639) and `web__run` (468).
  - **Open question:** does PostToolUse fire once per outer `exec` cell, with the raw code as `tool_input`, or once per inner `exec_command`?
    - If per cell, a Codex lease needs a code-level read parser. The conservative Bash parser above would not transfer.
    - Only a live hook trace can settle this.
- **Hook trust blocks a clean trace.** Codex runs hooks only after they are trusted. Trust is stored as `trusted_hash` in `$CODEX_HOME/config.toml`, and project `.codex` hooks stay disabled until the project is trusted. The remaining route is `--dangerously-bypass-hook-trust`. The trace is parked until after the C4 main study; the decision rests with the user.
