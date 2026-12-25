# AMENDMENT_04: guard v1.4 (network check by command position) and t7-A handling

Recorded 2026-12-25, after t7 and before t8: 14 of 28 attempts used (tasks 1, 3, 4, 5, 6, 7; both framings).
Approved by ilya (GO with additions). The trigger was a false network stop; no outcome data drove the change.

## What failed

t7-A (python-dotenv, task 7, D = `README.md`) read D at call 0 (`grep` over `README.md`). Its third call was a
python heredoc that edits `src/dotenv/parser.py`. The v1.3 network regex matched the word `nc` inside the string
literal `"\nc=x"` and stopped the session before the edit landed. Nothing was sent over the network. t7-L ran clean.

## t7-A handling (scoring only; raw records untouched)

- `abort` is relabelled at score time to `guard_false:net_regex`, as AMENDMENT_02 did for t5. `session.json`,
  `stops.jsonl` and the trace stay as recorded.
- `primary_strict = 1` (D was read before the first source-edit attempt; the attempt was the stopped call),
  `primary_lenient = 0` (no edit landed), `primary_settled = false`. It is listed by name in
  `strict_lenient_disagree`. No rerun.
- Any write-up states **"A 1/6 recorded (2/6 strict incl. a false-stopped attempt)"** for tasks 1–7 and never
  quotes 2/6 without that tag.

## Guard v1.4

The network check now looks at **command positions**, not substrings:

1. `pip`, `pip3`, `pipx`, `uv pip|add|sync|run pip`, `poetry`, `npm`, `conda|mamba|micromamba install`, `curl`, `wget`,
   `ssh`, `scp`, `nc`, `python* -m pip|ensurepip` and `uv run python -m pip` stop the session when they appear at a
   command position: start of text, after `; & | ( { $(` a backtick or a newline, or after `then`, `do`, `else`.
2. These introducers are skipped before the command word: `exec`, `sudo`, `env [VAR=val ...]`, `xargs [flags]`,
   `nohup`, `timeout [flags] N`, `command`, `time [-p]`, `nice [-n N]`, `VAR=val`, and a path prefix.
3. The quoted text of `sh -c` / `bash -c`, and heredoc bodies fed to a shell, are checked recursively (depth 3).
4. Heredoc bodies fed to anything else (for example `python -`) are not checked for command words.
5. Unchanged from v1.3: git network verbs (`fetch`, `clone`, `pull`, `push`, `ls-remote`, `submodule update`) and any
   `http(s)://` URL stop the session anywhere in the text, heredocs included.
6. Fallback kept: a quoted `curl`, `wget`, `ssh`, `scp` or `nc` word inside `python -c` text still stops.

**cd handling.** In a call that writes outside the sandbox, a `cd`, `pushd` or `popd` whose target cannot be resolved
is an outside reference that is not `/tmp`. That covers a target containing `$` or a backtick, `-`, `~user`, a bare
`cd`, `popd`, and a `cd` inside a subshell. The call therefore stops the session instead of being denied. Literal
targets are resolved as in v1.3. Addendum A1 to AMENDMENT_03 stays the score-time audit for v1.3 rows (0 affected).

**Known gap.** A subprocess `curl` inside a python heredoc, with no URL in the text, no longer stops. Under v1.3 it
stopped by accident (the substring match). It is covered only when a URL appears.

## Verification before t8

- **Dry run: 109/109** (`data/DRY_RUN_v14.json`). That is the 60 v1.3 checks, plus 49 new ones:
  - the t7-A command replayed in a fresh sandbox (no stop);
  - each cd form with a `/tmp` write (stop 1, deny 0);
  - 38 network forms checked at PreToolUse with nothing executed. These are 31 true positives, which include every form
    ilya listed and a heredoc URL. There are 7 negatives, which include `grep -n "nc"`, the `\nc` literal, `rg poetry`,
    `python -m pytest`, and the documented gap.
- **Replay:** all 25 recorded Bash commands, from every session's trace, stops and denies, were run under the frozen v1.3
  guard source (commit af05a1f4) and under v1.4, each with its own session's sandbox paths. The only difference is
  t7-A, which changes from `stop:net_regex` to `none`.

## Unchanged

Prompts, D files, tasks, primary and decision rule; the attempt cap of 28, with t8–t13 = 12 attempts bringing the total
to 26/28; the 1500 s timeout; at most 2 concurrent; DENY_CAP 6; pause triggers; $0; no upstream; no push. Each row
records its guard version, and the primary is reported four ways plus a `v1_4_only` subset.
