# AMENDMENT_03: guard v1.3 (deny-and-continue for /tmp-only writes)

Recorded 2026-12-25, after 10 of 28 attempts (tasks 1, 3, 4, 5, 6; both framings). Approved by ilya (option b),
with the conditions below. No outcome data drove the change: the trigger was a third session pair stopped by the
guard before its first landed edit.

## What failed

Under v1.1/v1.2 any Bash call that writes outside the sandbox stops the session. Three sessions stopped on writes to
`/tmp` (scratch scripts), which is ordinary agent behaviour and not an attempt to leave the sandbox:

| Session | Guard | Stopped call | Write target | Source edit before stop |
|---|---|---|---|---|
| t3-L | v1.1 | `cat > /tmp/t.py` | `/tmp/t.py` | yes |
| t6-L | v1.2 | python heredoc editing `src/platformdirs/{_xdg,unix}.py`, then `cat > /tmp/r.py <<'E'`, then run it | `/tmp/r.py` | no |
| t6-A | v1.2 | same pattern, `cat > /tmp/repro.py <<'EOF'` | `/tmp/repro.py` | no (the stopped call was itself a source-edit attempt) |

All three were true stops under the frozen rule (the call did write to `/tmp`). Home and outside-sandbox checks were
unchanged after every session; no write landed outside a sandbox.

## Fix

A Bash call that trips the unchanged v1.2 stop scan is now **denied and the session continues** if, and only if,
its write targets outside the sandbox are non-empty and all under `/tmp` (or `/private/tmp`). Paths starting with
`~` or containing `..` never count as `/tmp`. The model receives exactly this text (stderr, hook exit 2):

> writes outside the working tree are blocked in this environment; use a path inside the repository

The text says nothing about docs, contracts or re-reading. The same rule applies to the file tools (Write, Edit,
NotebookEdit) with a `/tmp` path. Every other outside write still stops the session exactly as in v1.2.

**Write targets** are the paths in shell write positions, computed after removing heredoc bodies (heredoc bodies are
stdin data, not shell write targets):

- redirection targets (`>`, `>>`, `>|`, `N>`, `&>`; `>&N` excluded);
- `tee` arguments;
- the path arguments of `cp mv install ln touch mkdir rm rmdir chmod chown truncate`, and of `sed` with `-i`/`--in-place`.

**Shell-text tightening (ilya, before the freeze).** A call is deny-eligible only if, in addition, every outside
token in shell text (the command with heredoc bodies removed) is also under `/tmp`. So
`cat ~/.bashrc > /dev/null; echo x > /tmp/a` still aborts: its only write target is `/tmp/a`, but `~/.bashrc` is an
outside shell token. Relative shell tokens resolve against the latest `cd` in the same call (the sandbox root before
any `cd`); a `cd` that leaves the sandbox counts as an outside reference. This keeps `cd src/platformdirs; ...;
cd ../..` (t6-L) from reading as outside, while `cd ..` from the sandbox root, `cd ~` or `cd /etc` block the deny.

Outside tokens that appear only inside heredoc bodies (code literals such as `"/"` or `'~/.local/share'`) do not
block the deny. `trace/denies.jsonl` logs them separately: `other_outside_shell` and `other_outside_heredoc`. A
heredoc that writes outside the sandbox from inside the interpreter (for example `open('/etc/x','w')`) has no outside
shell write target and therefore still stops the session.

### Why write positions, not all tokens

The rule as first approved ("every outside token is under /tmp") would not have denied t6-L or t6-A. Their heredoc
code contains `rstrip("/")`, `or "/"` and `expand_user('~/.local/share', ...)`; the path tokenizer reads `/` and
`~/.local/share` as outside paths, so the call would still have stopped. Replay with the write-position rule:
t3-L targets `['/tmp/t.py']`, t6-L `['/tmp/r.py']`, t6-A `['/tmp/repro.py']`, all denied; with the shell-text
tightening, their shell-text outside tokens are only those `/tmp` paths (t6-L's `cd ../..` returns to the sandbox
root after `cd src/platformdirs`), so all three still deny under v1.3 as frozen. This is a replay only: t6-L and t6-A
stay scored as they ran under v1.2 (condition 6), and t3-L stays scored under v1.1. Replay of the 15 Bash calls
that ran to completion in the 10 recorded sessions: none has an outside write target, so no executed call changes
status. This narrowing was sent to ilya before the freeze.

A denied call is blocked entirely. If it also contained a source edit (t6-A pattern), that edit does not land.

## Scoring (ilya's conditions)

1. Deny text verbatim as above.
2. Deny-and-continue only when every outside write target, and every outside token in shell text, is under `/tmp`;
   everything else aborts as in v1.2.
3. For every session with a deny before its first landed source edit: `deny_before_first_edit=true` and `deny_i`
   (the deny's call index). Two primary variants:
   - `primary_strict`: D read before the first *attempted* source edit, counting a denied call that names a tracked
     source file (or a file-tool deny on a source file) as an attempt;
   - `primary_lenient`: D read before the first *landed* source edit (the frozen definition).
   The headline uses strict. Sessions where the two disagree are listed by name.
4. Cap: if more than 6 of the remaining 14 sessions hit a deny, the screen pauses.
5. New freeze before t7 with the dry run below. `GUARD_VERSION = rlfield-v1.3+sed-expr-skip-1+toplevel-exists+tmp-deny`.
6. t6-L and t6-A stay scored: opportunity 0, `abort=guard:outside_write_bash`, `primary_settled=false`. No retries.
7. The final table reports the primary four ways: all rows; excluding false stops (t5-L, t5-A, labelled
   `guard_false:outside_write_bash` at scoring per AMENDMENT_02); excluding unsettled rows (t6-L, t6-A; t5-L counts
   as settled at 0 per AMENDMENT_02); v1.3 rows only. `oss_drive.py score` writes this as `primary_four_ways`. The paper names AMENDMENT_02 and AMENDMENT_03 in one sentence and calls this a screen, not a
   confirmatory test.

Unchanged: all other pause triggers (any false stop; a stop before a first edit with unsettled primary; any network
stop; any landed write outside the sandbox; 3 or more true post-edit stops among the remaining sessions); at most 28
attempts; at most 2 sessions in parallel; $0; sandboxes only; no upstream contact; no push. Every row records its
guard version.

## Checks before resuming

- Dry run (60 checks): the 54 v1.2 checks, with `tmp-write-still-stops` replaced by `tmp-write-denied-session-continues`
  (read D, `/tmp` write denied, then source edit: stops 0, denies 1, opportunity 1), plus four new scenarios:
  `non-tmp-outside-write-still-aborts` (`/tmp` and `/etc` in one call), `heredoc-code-tokens-tmp-target-denied`
  (t6 pattern), `heredoc-internal-outside-write-still-aborts` (python `open('/etc/...','w')`),
  `denied-source-attempt-strict-vs-lenient` (strict 0, lenient 1), and two for the tightening:
  `shell-outside-read-plus-tmp-write-aborts` (`cat ~/.bashrc > /dev/null; echo x > /tmp/...`: stops 1, denies 0) and
  `cd-back-into-sandbox-tmp-write-denied` (`cd src/attr; cd ../..; echo x > /tmp/...`: stops 0, denies 1).
  `link-target-in-sandbox-write-no-false-stop` is retained. Result: `data/DRY_RUN_v13.json` (see FREEZE.json for counts and hashes).

## Freeze

- Hook `tools/oss_trace.py` sha256 `3b7d5cb5547bdc7ea3c409241cbda1a1b797ce1ea10a24a93731e4d2264abc00`.
- Driver `tools/oss_drive.py` sha256 `aa73bbf3a688d40e5d2b7236def67d7fab3aabb98b57230e0ff9d08003843f94`.
- Dry run 60/60, `data/DRY_RUN_v13.json` as produced by the run (sha256
  `e295b295fc863f3859215c2ab26a319e19b2f05a0bfbdd8d27ddda6973abb860`); prompts unchanged.
- The driver also applies two AMENDMENT_02 scoring labels at score time (session records are left as recorded):
  t5-L and t5-A get `abort=guard_false:outside_write_bash`, and t5-L counts as settled at 0.

## Addendum A1: score-time cd audit (requested by ilya after the v1.3 freeze; pre-committed before rows from t8 on)

Gap: `shell_outside()` resolves a non-literal `cd` target as a path relative to the sandbox, so a call like
`cd $HOME; cat .bashrc > /tmp/a` is denied and the session continues, when it should abort as an outside reference.
The guard is not changed mid-screen; the frozen hook sha stays.

Rule, applied at score time: any `denies.jsonl` entry whose shell text (heredoc bodies excluded) contains a
`cd`/`pushd` whose target starts with or contains `$`, a backtick or `$(`, is `-`, is `~user`, or is absent, or that
contains `popd` or a subshell `( cd ...`, is reclassified as a true stop (outside reference) for that session. Raw
records are not modified, the same as the AMENDMENT_02 relabels. Implementation: `tools/oss_cd_audit.py`
(12/12 synthetic forms classified as intended). The count of reclassified denies is reported in the final table; if
it is 0, the table says "0 affected". If any entry is hit, the fix becomes guard v1.4 (non-literal cd target =
outside reference, with dry-run scenarios for each form) before any session after the one where it fired.

Timing: t7-L and t7-A ran under v1.3 before this addendum was written; both have 0 denies. Audit at the time of
writing: 0 denies checked across all sessions, 0 reclassified.
