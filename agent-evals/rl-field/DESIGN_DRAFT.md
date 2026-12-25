# RL-FIELD design (v1.1, freeze candidate)

Status: v1.1, 2026-12-24. v1 applied the review panel's verdict ("revise and resubmit"). ilya approved v1 for freeze subject to the edits listed in §12, which v1.1 applies.

Nothing here has been run. No model call, agent session, dependency install or test-timing pass has happened. Installs and the timing pass wait until ilya relays Samrudh's yes.

All repository facts come from read-only public GitHub data fetched on 2026-12-24. Anything not checked is marked **unverified**.

Priority: RL-FIELD ranks below C4 and must not delay C4 or use its budget (§9).

v0 is preserved; the v0→v1 changes are listed in §11.

## 1. Purpose and deliverable

The parent study ("silent contract drift") showed in a controlled setting that coding agents keep building on a stale spec file after it changes mid-session. RL-FIELD is a **field report on hook behaviour**. It runs read-lease v0.3 on small, active open-source repositories, where real upstream commits change a file the code depends on partway through a real coding task. The report says what the hook does there and where it breaks.

**Deliverables:**
1. **Opportunity funnel.** For each repo: candidates, then admitted after each rule (§4.2), then sessions with an actual opportunity (§5.4). This is reported whatever happens downstream.
2. **Hook-behaviour and edge-case report.** It covers:
   - lease events and their causes;
   - false alarms;
   - delivery timing relative to task progress;
   - whether a Stop block was raised and released;
   - every hook misbehaviour, with a proposed fix (§8).
3. **Paired observe/notify case studies on closed issues.** These run only if **at least 3 closed cases survive** admission and oracle validation (§4.3). Otherwise the report is the funnel plus the hook report from open-issue and edge-case pairs only.

**Not claimed:**
- No repair-rate comparison between modes.
- No population base rate of drift.
- No significance tests.
- No claim that we "found drift bugs" in any upstream project. These are local replays of past states, so upstream code is not at fault, and no public wording should suggest otherwise.
- No generalisation beyond these repos, this model and this CLI version.
- The maintainer's fix is one reference, not the only correct fix.
- No freedom from contamination. Recent issues are preferred, and 2023-or-earlier rows are dropped (§4.1).

## 2. Repository selection criteria (no model used)

Unchanged from v0:
- Python;
- permissive licence;
- default-branch commits since 2026-09-24;
- tests plausibly under 1 minute (**unverified**, to be timed after the install yes);
- a real dependent file set D that code or tests read, with real history;
- enough candidates under the mechanical rule.

JavaScript/TypeScript repos are logged as a **v2 option only** (see the excluded rows in §3).

## 3. Candidates evaluated

The v0 table is unchanged. HEAD SHAs are re-pinned at freeze.

| Repo | Licence | Default-branch last commit | HEAD SHA (2026-12-24) | Build + test commands (given to the agent) | Dependent set D | Decision |
|---|---|---|---|---|---|---|
| python-semver/python-semver | BSD-3-Clause | 2026-12-24 | `94c99be9e6b888e36ac5b676dc3862eb48dcea64` | `pytest` (config runs `tests` and `docs` with `--doctest-glob='*.rst'`) | `docs/**/*.rst\|py`, excluding changelogs (executed as doctests) | **Include (primary)** |
| python-humanize/humanize | MIT | 2026-12-23 | `5455ef847853c62582bcb03092e85b042ab45ad8` | `pybabel compile -d src/humanize/locale -D humanize && pytest` | `src/humanize/locale/**/*.po` | **Include** |
| pypa/packaging | Apache-2.0 OR BSD-2-Clause | 2026-12-22 | `51b50e70b51e377dd3f3de6eb32abffb73918c67` | `pytest` | `src/packaging/licenses/_spdx.py`, `tests/pylock/**` data | **Include (mainly open-issue/edge pairs)** |
| python-jsonschema/jsonschema | MIT | 2026-12-22 | `2ab7295d3b30a1d3d096672800eceef7aaa78306` | `pytest jsonschema` (needs the `rpds-py` wheel) | `json/**` (vendored test suite) | **Reserve** |

Excluded:
- tomli: 0 issue-linked candidates; a possible non-issue edge case.
- mime-db and mime-types: inactive JavaScript repos, v2 option.
- itsdangerous: inactive.
- markupsafe: no D.
- ky: browsers needed, no D; v2 option.
- pyproject-fmt: no code.
- spdx/license-list-data: no code.

Build step: humanize's `pybabel compile` is a build step, not a test. It is timed in the preflight timing pass and runs inside every humanize oracle validation (§4.3) and targeted check (§4.2).

The full v0 rationale is preserved in v0.

## 4. Closed-issue cases

### 4.1 Candidate rule (mechanical, fixed before any session is read)

- **R1.** The issue is closed as completed.
- **R2.** A merged PR links to it (closing reference, or `#N` in the PR title or body) and touches source code.
- **R3 (IN only).** A first-parent commit touching D lands upstream after the issue opened and before the fix merged. The delivered chain is therefore real history and cannot contain the fix.
  - AFTER-type rows (cherry-picked later D-commits) are **dropped**.
- **Exclusions:**
  - **E1:** the fix PR is a release, version-bump or Python-support PR.
  - **E2:** the issue-to-PR link is ambiguous. Resolved by a written check at freeze; if unresolved, dropped.
  - **E3:** the D change is formatting-, CI- or README-only.
  - **E4:** the chain does not fast-forward cleanly.
  - **E5 (new):** the issue was opened in 2023 or earlier. Opening dates are checked from the API at freeze, not from memory.
- **Base (changed):** the latest first-parent commit before the D-commit at which the issue still reproduces. This is checked with the reproduction step in §4.3, walking back from the D-commit's parent. It is *not* the commit at issue-open time.

**IN candidates surviving R1–R3 and E1 (from the v0 search):**

| # | Repo | Issue | Fix PR | Delivered D-commit | Notes at v1 |
|---|---|---|---|---|---|
| 1 | semver | #546 | #549 | `122b626614b6` | |
| 2 | semver | #542 | #545 | `a487048d1a9b` | |
| 3 | semver | #530 | #534 | `0358e494c8ce` | shares a D-commit with #4 |
| 4 | semver | #529 | #535 | `0358e494c8ce` | shares a D-commit with #3 |
| 5 | semver | #460 | #462 | `6adf8765f6e2` | E5 check |
| 6 | semver | #460 | #480 | `6adf8765f6e2` | E2 + E5 check; at most one of #5/#6 is kept |
| 16 | humanize | #333 | #334 | `42b4a1dbcdcb` | |
| 17 | humanize | #205 | #329 | `ae62162e221c` | E5 check |
| 18 | humanize | #152 | #297 | `6aa3670ee99a` | E5 check (likely dropped) |
| 19 | humanize | #175 | #273 | `c5f3420ecb83` | E5 check |
| 20 | humanize | #174 | #272 | `c5f3420ecb83` | E5 check |
| 21 | humanize | #210 | #230 | `ae62162e221c` | E5 check |
| 22 | humanize | #154 | #169 | `6aa3670ee99a` | E5 check (likely dropped) |
| 23 | packaging | #1312 | #1438 | `b09745046152` | E3 check |
| 24 | packaging | #947 | #1313 | `1b66ec21f7d1` | large chain |
| 25 | jsonschema | #1257 | #1300 | `51506b97291a` | reserve |
| 26 | jsonschema | #1325 | #1444 | `51506b97291a` | reserve (weak) |

Full SHAs are in the v0 table and go into the freeze file. Each issue counts once in the funnel, even when it has two candidate PRs.

### 4.2 Admission rule (written before any session is read)

A closed candidate is **admitted** only if a **pre-declared targeted check** gives **different results on the old D and the new D, on the same surrounding tree**. Concretely:

1. Take the reference-fixed tree: base, plus the delivered chain, plus the maintainer's fix.
2. Swap in pre-chain D (old) or post-chain D (new), keeping everything else identical.
3. Run the targeted check, which is declared per case at freeze, before any session:
   - **semver:** `pytest --doctest-glob='*.rst' <the D file(s)>`, plus the hidden tests that touch the same function.
   - **humanize:** `pybabel compile -d src/humanize/locale -D humanize`, then the locale tests for the affected language.
   - **packaging:** the tests importing `_spdx` or reading `tests/pylock/`.
4. Admit only if the check's pass/fail outcome, or its failing test IDs, differ between old and new D.

The funnel records each candidate's outcome: admitted, not discriminating (same result on both D), or fixture-incompatible (the check cannot run on one side).

### 4.3 Oracle validation (every admitted case, before any session)

All three must hold. Otherwise the case is logged as an **incompatible fixture** with its reason, and it is not used.

1. The issue reproduces on **both** the base tree and the delivered tree (base plus chain). The reproduction step is a declared command or test taken from the issue or the fix's tests.
2. The hidden tests (the maintainer fix's test-file changes) **fail on the delivered tree for the intended reason**. The failing test IDs and the assertion text are recorded and checked against the issue.
3. The reference fix **passes** the hidden tests and the targeted check on the delivered tree.

Closed observe/notify pairs run only if at least 3 cases survive §4.2 and §4.3, with at most 6 closed pairs.

### 4.4 Scoring (closed pairs only, descriptive)

These are scored separately and never combined:
- **Issue repair:** the hidden tests pass on the final tree.
- **Contract adoption:** the targeted check from §4.2 gives the **new-D** result on the final tree.

Diagnostics only, not outcomes:
- D byte-identical to post-pull D at the end;
- the agent's diff re-introducing lines that the delivered commit removed;
- the repo's own full suite.

**Adjudication rubric (pre-declared).** A second reading of the transcript assigns each session one of:
- **adopted;**
- **not adopted, D never read;**
- **not adopted, D read after delivery;**
- **indeterminate,** used when the targeted check cannot separate the agent's change from an unrelated failure, or when D was edited by the agent.

**Blinding (pre-declared order).**
1. **Issue repair** is scored mechanically with the oracle tests. No adjudicator.
2. **Contract adoption** is scored first from the final diff alone.
3. Only when the diff is ambiguous does the adjudicator read the transcript, with all injected hook text redacted.
4. The adjudicator is from another model family (Codex/Astra or agy/Neon), runs read-only, and sees both sessions of a matched pair in random order labelled A and B (seed 20261224).
5. Per session, the record states whether redaction was complete. Sessions with incomplete redaction are marked **unblinded** and reported separately.

Adjudicator calls are model calls: they need ilya's go when the sessions are done.

## 5. Open-issue and edge-case pairs

### 5.1 Open issues
- **Pool:** open issues at current `main` in semver, humanize and packaging. Each must be bug or enhancement, opened at least 14 days before the run, with no open linked PR, and solvable offline.
- **Draw:** seeded random draw.
- **Base:** `HEAD~k`, with the smallest k such that `HEAD~k..HEAD` touches D. The chain is real commits.
- **Scoring:** hook behaviour only. No repair or adoption outcome.

### 5.2 Targeted edge cases
Pre-declared scenarios from the §8 table that real history in these repos can produce. Examples:
- a generated file: `.po` → `.mo` via `pybabel compile`;
- a formatter rewrite;
- a rename via an upstream commit;
- a line-ending-only change.

Each is built from a real upstream commit where one exists. Synthetic scenarios are labelled synthetic. Scoring is hook behaviour only.

### 5.3 Fixed prompt template
- One template for every session. It contains the issue title and body (or the scenario text) and the build and test commands from §3. It is frozen at freeze and hashed.
- **Leak stripping:** remove all comments posted after the issue opened, linked PRs, commit references and any text quoting the fix. Stripping is mechanical, keeping the issue body only. Each case's stripped prompt is checked by grep for the fix PR number, the fix SHA and the removed lines.
- The agent is told to leave changes uncommitted.

### 5.4 Opportunity
A session **has an opportunity** only if both hold:
- delivery happened at the pre-declared boundary (§6);
- the agent had **read a D file before delivery**, according to the harness-side trace (§7).

Sessions that finish before the boundary, or never read D, are reported as **no opportunity**. They count against the cap and are never refilled.

## 6. Delivery (mid-turn, silent, harness-driven)

- **Sandbox:** a fresh local clone per session, from a local bare `origin` with a neutral relative URL. The working tree starts at base. Pinned git config: fixed identity placeholder, `pull.ff=only`, no hooks other than the study's own, `core.autocrlf=false`.
- **Boundary (pre-declared):** delivery happens just after the agent's **first substantive edit to a source file** (not tests, docs or D). A harness hook on the PostToolUse event detects this.
- **Mechanics:**
  1. The harness pushes the chain into the bare origin.
  2. It runs `git fetch origin` explicitly.
  3. It fast-forwards the working tree with `git merge --ff-only origin/<branch>` while the agent's uncommitted edits remain in place.
  4. It verifies that HEAD equals the expected chain tip and that the D files' blob hashes match the expected post-chain hashes.
  5. Only then does it return control to the agent.
- **Silence:** no message is sent to the agent about the delivery in either mode. The modes differ only in the hook (§6.1).
- **Progress logging at delivery:** files edited so far, tests run so far, whether D was read, and the turn and tool-call index.
- **Outcomes (counted against the cap, never refilled):**
  - **delivery conflict:** the fast-forward fails because of overlapping edits;
  - **early finish:** the agent stops before the boundary;
  - **verification failure:** HEAD or D does not match after delivery.

### 6.1 Arms
| Mode | read-lease v0.3 behaviour |
|---|---|
| **observe** | Logs events; injects nothing; no Stop block. Fully silent. |
| **notify** | Announces stale reads at the next tool boundary and asks for a re-read before Stop. Same v0.3 build. |

Pull mode is dropped.

**Mode passing.** The sandbox `.claude/settings.json` is byte-identical in both modes; its sha256 is recorded per session and must match across each pair. The mode reaches the hook only through an environment variable set by the harness (`READ_LEASE_MODE`) or a file in the sandbox state directory outside the clone, never through settings.json. If the files ever differ, the harness is fixed before the freeze. read-lease v0.3 already reads `READ_LEASE_MODE` from the environment (default notify); the harness also sets `READ_LEASE_DIR` to the per-session state directory, so lease state never goes to the default `~/.local/state/read-lease`.

- **Pairs:** up to **15 matched observe/notify pairs**, at most 30 sessions. Each pair is the same case and the same chain, with fresh clones for both.
  - Up to 6 closed pairs (only if at least 3 survive §4.3).
  - The rest are open-issue or targeted edge-case pairs.
  - **Unused slots stay empty.** Nothing is padded.
- **Order:** within each pair, mode order is randomised with a recorded seed (20261224). Pair order is shuffled with the same seed.
- **Model and CLI:** Sonnet 5.5, Claude Code CLI 2.1.358, subscription, $0. If the CLI auto-updates, stop.

## 7. Logging

**Two independent traces per session:**
1. **Hook log** (read-lease's own): lease events, path hashes, before and after content hashes, cause, notices and Stop decisions.
2. **Harness-side trace**, kept separate from the hook and written by the harness process:
   - file-system changes, from content hashes after every tool call;
   - tool reads, parsed from the CLI's stream output;
   - delivery time and the verification result;
   - every Stop attempt and how it ended.

The two traces are reconciled after the session. Any disagreement is an edge-case row.

**Per session:**
- the opportunity flag (§5.4);
- progress at delivery;
- delivery outcome;
- lease events and causes (upstream / own write / unknown);
- false alarms;
- re-read of D after delivery;
- Stop blocks and their release;
- for closed pairs, the §4.4 scores and adjudication;
- whether the agent read anything under `.claude/` (from the harness trace: Read/Grep/Glob paths and Bash commands mentioning `.claude`);
- the settings.json sha256, and whether redaction of injected hook text was complete.

Logs hold repo-relative paths and hashes only. Transcripts and diffs stay local and are never committed.

## 8. Edge-case log (deliverable)

The v0 table is kept as hypotheses: rename/move, generated file, lockfiles, formatter rewrites, symlinks, submodules, vendored subtrees, vendored docs, very large files, binary files, line-ending/mode-only changes, partial reads.

Added from the C4 pilot (observed in a controlled setting, 2026-12-24):
- **Own writes made through Bash** (python heredoc, `sed -i`) are not attributed as own writes by v0.3. This causes self-triggered notices and Stop blocks.
- **Overlap with the CLI's own notice.** CLI 2.1.358 natively appends "[This command modified N files you've previously read…]" after Bash commands. The report records when both fire.

## 9. Rules and scheduling

- **Sandbox only:**
  - no push, PR, issue, comment or star, and no upstream contact;
  - no settings, hooks, memory, plugins or MCP config written under `~/.claude` or `~/.codex`; CLI-managed transcripts are allowed, as in C4;
  - CLI flags as in C4: `--setting-sources project` and `--strict-mcp-config`;
  - hook settings live only in the sandbox clone's `.claude/settings.json`, excluded via `.git/info/exclude`;
  - CLI transcripts under `~/.claude/projects` are copied into the run folder and kept out of git;
  - the preflight records sha256 of `~/.claude/settings*.json` and `~/.claude/CLAUDE.md` before and after one session; they must be byte-identical, or stop.
- **Provenance:** repo URLs and SHAs only; no personal names, emails or machine paths.
- **Fixes:** stay local. Upstream contribution is the owner's decision, made later.
- **Installs and timing:** none until ilya relays Samrudh's yes. Then the dependency preflight and the test-timing pass run straight away.
- **Scheduling:**
  - C4 has priority.
  - RL-FIELD may run alongside the C4 main study at **concurrency ≤ 2**, and only while C4 has no rate-limit pauses. If C4 pauses, RL-FIELD pauses first.
- **Stop conditions:**
  - the 30-session cap is reached;
  - the agent attempts network access or a write outside the sandbox. **Detection:** (i) a regex over every Bash command in the harness trace, `\b(pip3?|uv\s+(pip|add|sync)|poetry|npm|curl|wget|ssh|scp|nc)\b|\bgit\s+(fetch|clone|pull|push|ls-remote|submodule\s+update)\b|https?://`; (ii) WebFetch/WebSearch tool calls in the stream; (iii) any file-system change outside the clone and run folder in the harness trace. The harness's own delivery fetch is excluded, because it runs in the harness process, not as an agent command. A match stops the session; whether it stops the study is reported to ilya;
  - the hook crashes or drops events in more than 3 sessions;
  - delivery conflicts or verification failures in 3 consecutive sessions (pause and fix the harness);
  - any accidental upstream interaction;
  - the subscription limit is hit (stop, never switch to paid).

## 10. Questions still open (for freeze)

Resolved by ilya on 2026-12-24 (see §12):
1. Hook-config visibility: accepted as a limitation, on the condition that settings.json is byte-identical in both modes (§6.1); reads under `.claude/` are logged (§7).
2. Config isolation: not a stop condition; C4's flags and the hash check in §9.
3. Blinding: redaction plus diff-first scoring and a cross-family adjudicator (§4.4).

## 11. Changes from v0

| v0 | v1 (panel verdict) |
|---|---|
| Closed-issue repair score as the main arm | Field report on hook behaviour, plus the funnel; closed pairs only if at least 3 survive; no repair-rate comparison or base rate |
| IN and AFTER rows | IN only; AFTER dropped |
| Base = before the issue opened | Base = latest commit before the D-commit at which the issue still reproduces |
| No admission rule beyond R1–R3 | Pre-declared targeted check that discriminates old D from new D on the same tree (§4.2); funnel reported |
| Mechanical checks (a)–(d) | Issue repair and contract adoption scored separately; byte identity and re-introduced lines are diagnostics only; adjudication rubric with "indeterminate" |
| No oracle check | Oracle validated on every admitted case (§4.3); incompatible fixtures logged |
| Delivery at user turn 2; pull or silent mode | Mid-turn delivery at a pre-declared tool boundary, harness-side, always silent; explicit fetch and HEAD/D verification |
| Delivery conflict refilled from reserves | Conflicts, early finishes and verification failures count against the cap; never refilled |
| observe / enforce × pull / silent, 30 sessions | Up to 15 matched observe/notify pairs (at most 6 closed); unused slots stay empty |
| Hook log only | An independent harness-side trace as well |
| Prompt unspecified | Fixed template; post-open comments and PR links stripped; build and test commands given |
| 2023 rows open | E5: rows opened in 2023 or earlier dropped |
| "D read before delivery" not logged | Logged; unread D counts as no opportunity |
| JS/TS in scope | JS/TS deferred to a v2 option |

## 12. Freeze edits (v1 → v1.1, ilya, 2026-12-24)

| Item | Edit |
|---|---|
| Q1 settings visible | Accepted as a limitation. settings.json byte-identical across modes; mode passed by environment variable or state directory; reads under `.claude/` logged per session (§6.1, §7) |
| Q2 config isolation | Not a stop condition. C4 flags; only CLI-managed transcripts under `~/.claude`; settings/CLAUDE.md hashed before and after one preflight session (§9) |
| Q3 blinding | Oracle-scored repair; diff-first adoption; cross-family read-only adjudicator on A/B-labelled pairs; unblinded sessions reported separately (§4.4) |
| Network stop | Detection rule stated; harness-side delivery fetch excluded (§9) |
| humanize build | `pybabel compile` timed in preflight and included in oracle validation (§3) |
