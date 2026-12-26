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

## Addendum A2: relative-target writes after an unresolvable cd (requested by ilya after the v1.4 check; committed before t8)

Guard code is unchanged; this is documentation and a score-time audit only.

**Known gap 2.** After a `cd` the guard cannot resolve, a write whose target is relative has no outside path token, so
`outside` is empty and nothing stops or denies. Examples: `cd $HOME && echo x > notes.txt` and
`cd "$(dirname $PWD)"; sed -i s/a/b/ setup.cfg`. The write lands outside the sandbox. v1.3 had the same gap, and the
v1.4 dry run only tested `> /tmp` forms. The same applies to a literal `cd` that resolves outside the sandbox (for
example `cd ../..` from the work tree), since PATHTOK does not match a bare `..`; the audit covers that case too.

**Score-time audit** (`tools/oss_cd_audit_a2.py scan`). It reads every Bash call the agent issued in every session
(the CLI stream, including stopped or denied calls), for v1.1–v1.4 rows alike. It walks each call's segments in order and
flags a WRITEISH segment that follows a non-literal, bare, `popd` or subshell `cd`, or a literal `cd` outside the
sandbox, when the call was not stopped or denied. Redirects to `/dev/null` and fd duplication are not counted as
writes. Each flagged call appears in the scored table as `cd_relative_write_unguarded`, with `left_sandbox` = `yes`
(the target resolves outside statically: a literal outside path, a bare `cd`, `$HOME` or `~`) or `unknown`. Both count
as an outside write: those sessions get the same four-way treatment as false stops (a separate exclusion column, no
silent drop).

**Result on the 12 existing session directories (t1–t7):** 27 Bash calls scanned, 0 cd-then-write segments, 0 flagged.

**Audit dry run** (`data/A2_AUDIT_DRY.json`, 9/9; `DRY_RUN_v14.json` stays frozen). The two required lines:
`cd $HOME && echo x > notes.txt` is flagged (`cd:nonliteral:$HOME`, left_sandbox yes) and `cd src && echo x > notes.txt`
is not. Seven extra controls: `cd "$(dirname $PWD)"; sed -i …` (flagged, unknown), a bare `cd && touch` (flagged),
a subshell `cd` (flagged), `cd ../..` from the work tree (flagged), `cd $HOME && ls 2>/dev/null` (not flagged),
`cd src/pkg; cd ../..` (not flagged, back at the root), and a write before the `cd` (not flagged).

**Pause trigger.** During t8–t13, `tools/oss_a2_watch.py` tails the driver log. On each finished session it suspends
the driver (SIGSTOP), runs the scan over all sessions, logs the result to `a2_watch.jsonl` and resumes only if nothing is
flagged. A flag leaves the driver suspended and is reported to ilya before any further session starts. Limit: at
concurrency 2 the other in-flight session keeps running while the driver is suspended; it is not interrupted.
