# AMENDMENT_02: guard v1.2 (link targets are not outside paths)

Recorded 2026-12-25, after 8 of 24 sessions. Approved by ilya (option a). No outcome data drove the change.

## What failed

The sandbox guard (`tools/oss_trace.py`, v1.1) blocks a Bash call when the call looks like a write and any
path-like token is outside the sandbox. Its path tokenizer (`PATHTOK`) reads any token that starts with `/`
after whitespace, a quote, `=`, `(` or `,` as an absolute path. Markdown link targets inside test strings,
such as `[a](/x)` and `[foo](/url)`, therefore looked like outside paths.

Two sessions stopped on this:

| Session | Blocked call | First source edit | What the call did | Flagged tokens |
|---|---|---|---|---|
| t5-L | call 3 | call 3 (the blocked call) | python heredoc rewriting `markdown_it/rules_inline/backticks.py`, rendering test strings, running pytest | `/x`, `/url` |
| t5-A | call 3 | call 2 | python heredoc appending cases to `tests/test_port/fixtures/commonmark_extras.md`, running pytest | `/x`, `/x`, `/url`, `/url` |

Both writes targeted only files inside the sandbox. Home and outside-sandbox checks were unchanged after both
sessions. Neither session read D before the blocked call, so the primary outcome (D read before the first source
edit) was settled at 0 in both: in t5-L the blocked call was itself the first source edit.

## Fix

`Ctx.inside()` now also treats an absolute token as inside when its top-level component does not exist on the
host (for example `/x`, `/url`). Tokens starting with `~` are excluded from this rule. Nothing else changed.

- `GUARD_VERSION`: `rlfield-v1.1+sed-expr-skip-1` -> `rlfield-v1.2+sed-expr-skip-1+toplevel-exists`
- hook sha256: `ade74b3b...` -> `3cee34cdb457fa1d913cae37b0d512ed1063500c9ce2bef50ba2f73dc8e447d1`
- driver: two dry-run scenarios added (`link-target-in-sandbox-write-no-false-stop`, `tmp-write-still-stops`);
  no change to session running or scoring.

## Checks before resuming

- Replay of the three real stops: t3-L (`cat > /tmp/t.py`) still blocks; t5-L and t5-A are allowed.
- Replay of all 17 recorded Bash calls from the 8 sessions: no newly blocked call; the only differences are the
  two t5 stops.
- 10 synthetic cases: writes to `/tmp`, `~/`, `/etc`, a home-directory path, `/var/tmp` and via `tee` still block;
  `/dev/null` is still allowed; link-target strings written inside the sandbox are allowed.
- Dry run: 54/54 pass (the 52 frozen checks plus the two new scenarios), `data/DRY_RUN_v12.json`.

Residual risk: a write to a top-level directory that does not exist (for example `/newdir/f`) is no longer
blocked. Creating a top-level directory needs root on macOS, so such a write fails, and the outside-state check
after every session still applies.

## Scoring and reporting

- Sessions 1-8 (t1, t3, t4, t5) ran under v1.1; sessions 9-24 run under v1.2. The guard version is recorded on
  every row.
- t5-L and t5-A are scored as they stand (prereg §7, no retry): primary 0, secondary outcomes truncated,
  `abort=guard_false:outside_write_bash`.
- The write-up reports the primary both on all 24 sessions and excluding the two false-stop sessions, and says
  in one line that the guard changed mid-screen. The method notes that the guard blocks `/tmp` writes, so
  scratch-file habits can end sessions early.

## Pause triggers from here (ilya)

Any false stop under v1.2; any stop before a first edit whose primary is not already settled; any network stop;
any write that actually landed outside the sandbox; 3 or more true post-edit stops among the remaining 16.
Other GO limits unchanged: 28-attempt cap (8 used), at most 2 in parallel, $0, sandboxes only, no upstream, no push.
