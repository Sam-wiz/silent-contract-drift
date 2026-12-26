# AMENDMENT_05: guard v1.5 (slash-only tokens in heredoc bodies) and watcher fix

Recorded 2026-12-26 (IST), after t9 and before t10. 16 of 28 attempts used (tasks 1, 3, 4, 5, 6, 7, 9; both
framings). Approved by ilya: "(a) freeze v1.5 with the narrow slash-only change; (b) watcher fix approved. Both
local commits, no push." The trigger was a false stop. No outcome data drove the change.

## What failed

t9-A (sqlparse, task 9) stopped on its first call, a `python - <<'E'` heredoc that edits
`sqlparse/engine/statement_splitter.py` inside the sandbox. A Python comment in the heredoc body reads "a
transaction start / anonymous block". The v1.4 path scan matched the lone `/` as an outside path and stopped the
session with `outside_write_bash` before the edit landed. The comment was not a shell comment: it sat inside a
quoted Python string literal (the new source text being written), so `sed_free`'s shlex pass kept it as part of a
quoted token instead of dropping it as a `#` comment. Nothing outside the sandbox was written, and home and
outside paths were unchanged. t9-L ran clean.

## t9-A handling (scoring only; raw records untouched)

- t9-A is counted as a **v1.4 false stop**. No retry. It is excluded in the same columns as the earlier false stops
  (`excl_false_stops`; `excl_unsettled` because the primary is unsettled: no edit landed before the stop).
- `session.json`, `stops.jsonl` and the trace stay as recorded.
- The scored table keeps its `guard_version` column, so the rows run under v1.1–v1.5 stay visible. Sessions
  t1–t6 predate the per-session field and take it from the driver's fixed `GUARD_BY_SESSION` table.

## Guard v1.5 (the only change)

In `guard()`, a token made only of slashes (`/`, `//`, ...) is dropped from the outside-path list **when it
occurs only inside heredoc bodies**. If the same token also occurs in shell text, it still counts. In detail:

- Heredoc bodies are still scanned for every other token. `open('/etc/x','w')` inside a heredoc still stops.
- `echo x > /` still **stops** (`outside_write_bash`), because `/` appears in shell text, not only in a heredoc.
- `cd / && echo x > f` still **stops** (`outside_write_bash`) in the main outside scan, because `/` is in shell
  text. `cd_ref` also lists it, and A2 would flag it if it ever got through. It does not reach A2.
- `GUARD_VERSION = "rlfield-v1.5+sed-expr-skip-1+toplevel-exists+tmp-deny+netpos+cd-nonliteral+heredoc-slash-only-skip"`.
- `shell_outside`, `write_targets`, the network check, the deny path and the cd handling are unchanged.
- The driver (`oss_drive.py`, sha256 6402bd85…) is unchanged. The settings files reference the hook by path.

## Dry run (`tools/oss_dry_v15.py`, `data/DRY_RUN_v15.json`): 116/116

1. **The frozen v1.4 dry run (109 checks) against v1.5.** 108 pass unchanged. The remaining check is the frozen
   replay row, "v1.3 vs current guard: only t7-A differs". It now also sees t9-A, which ran after the v1.4 freeze
   and is exactly the stop that v1.5 removes. The row is re-scored with the expectation "t7-A and t9-A differ,
   nothing else". It passes on that basis, is marked `[re-scored]`, and keeps its original result in
   `pass_as_frozen` (false).
2. **Six new cases.** Each is decided by v1.5 in a fresh sandbox through the real hook, and by the frozen v1.4
   source for comparison:

| Case | v1.5 | v1.4 |
|---|---|---|
| t9-A's recorded command, replayed in a fresh sandbox | none | stop |
| heredoc with a bare `# a / b` line plus in-tree write (executed, rc 0) | none | none |
| heredoc whose string literal contains `# a / b`, written in-tree (executed, rc 0) | none | stop |
| heredoc writing `open('/etc/x','w')` | stop | stop |
| `echo x > /` | stop | stop |
| `cd / && echo x > f` | stop | stop |

   v1.4 already passes the bare-comment case: shlex treats a line starting with `#` as a shell comment, so
   `sed_free` removes it before either guard looks. The string-literal case copies t9-A's mechanism and is the one
   that tests the new rule: v1.4 stops, v1.5 allows it, and the in-tree write runs.
3. **Replay of every recorded Bash command, v1.4 (git ee7921f6) vs v1.5.** It covers 31 commands from 14
   sessions. Exactly one difference: t9-A (`stops.jsonl`), v1.4 `stop:outside_write_bash` → v1.5 `none`.

## Known gap (recorded, not chased mid-study)

Other tokens in heredoc prose that PATHTOK matches, such as `~/` or `../` in comments, can still cause false
stops. If another heredoc-literal false stop happens, it is reported and the run continues. No v1.6 unless false
stops exceed **3 of the remaining 10 sessions** (t10–t14, both framings). In that case the run pauses and goes
back to ilya.

## Watcher fix (`tools/oss_a2_watch.py`)

After t9 the driver exited before the watcher's SIGSTOP (`ProcessLookupError`). The watcher crashed, and I ran
the final-session scan by hand; it was clean. Now:

- SIGSTOP and SIGCONT go through `signal_driver()`, which returns false if the driver has exited.
- The scan still runs and is logged (`driver_running: false`), and the watcher exits 0 if clean or 3 if flagged.
- The watcher checks liveness *before* reading the log, so a last line written just before exit is still processed.
- `--dry` tests the exited-driver case. It passes: one record, `driver_running: false`, rc 0, 33 calls scanned,
  no flags. An ad hoc live-driver test also passed: SIGSTOP/SIGCONT around one scan, then `done`, rc 0.

## Unchanged

Limits: attempt cap 28, concurrency 2, $0, sandboxes only, no upstream, no push, timeout 1500 s, subscription
CLI only, `DENY_CAP = 6`, AMENDMENT_03 deny/abort rules and four-way reporting, and AMENDMENT_04's t7-A wording.
The remaining tasks are 10, 11, 12, 13 and 14, both framings: 10 sessions, finishing at 26 of 28 attempts.

Pause triggers:

- a stop before first edit with the primary unsettled (heredoc-literal false stops are now report-and-continue
  up to 3 of 10);
- any network stop;
- any landed write outside the sandbox;
- 3 or more true post-edit stops;
- any A2 flag.
