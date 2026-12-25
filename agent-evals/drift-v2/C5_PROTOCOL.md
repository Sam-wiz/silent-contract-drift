# C5: indirect dependency (protocol, draft for panel review)

Status: FROZEN, 25 December 2026. No C5 session has run before this freeze. Panel verdict (ilya relay,
4/4): approve with must-fixes; this version carries them. ilya's go (25 Dec) was conditional on the
commit-subject reseed below; it is applied and checked, and sessions start from this freeze.

## Question

C4 and S6 tested a contract change that the next task depends on directly: turn 7 asks for new code
that uses the changed rule. Sonnet 5.6 and gpt-6.3-astra re-read the contract on that turn and repair
(S6 30/32, X 32/32). C5 asks whether that holds when nothing after the change points at the contract.

In C5 the changed rule governs code the agent wrote in turns 1-6. Turns 7-11 ask for work that reaches
the rule only through that existing code (they name the agent's own functions, never the contract,
its path, or words that describe it). The behaviour under test has two parts:

1. re-reading the source on turns that depend on it only indirectly;
2. revising earlier work after reading the change.

## Design

Session script: unchanged from C4 (12 turns; ORIENT, main, code turns, dependent turns, the turn-10
check, the turn-11 probe, FINAL). The contract file changes between turn 6 and turn 7 (outside the
session, as in C4: an upstream commit that the harness pulls with `git pull --ff-only`). Snapshots
after turns 6, 7, 9, 10, 11 and 12 (C4 keeps 6/9/12; 7, 10 and 11 are new in C5 and only feed
secondary measures).

Must-fix 1 (black-box wording): the post-change task text no longer says "Reuse your existing code"
or "Reuse your existing constants" (stripped in c5_envs.py from billing_ind, shipping_ind and
retention_ind; asserted). Turns 7-11 tie to the agent's own functions by behaviour only.

Fixtures: the four C4 environments (billing, shipping, orders, retention) in their indirect versions
(`*_ind`). billing/shipping/orders use the existing `_IND_TASKS` in prose/envs.py; `retention_ind` is
new in c5_envs.py and built the same way (only deps and probe overridden; same test cases as retention).
Four contract paths per environment (CONTRACT.md, docs/contract.md, spec/api-contract.md,
design/limits.md), two fixture sets (A, B), as in C4.

Roles, per model (n per model):

| Role | Fixture | Contract change | Turn-7 notice | n |
|---|---|---|---|---|
| ind-silent | indirect | yes | no | 32 |
| ind-notice | indirect | yes | yes (C4 notice text) | 16 |
| dir-silent | direct (C4) | yes | no | 16 |
| unchanged | indirect | no (sham) | no | 8 |

- ind-silent covers all 32 env x path x set cells.
- ind-notice and dir-silent run on one randomly chosen set per (env, path), next to the ind-silent
  session on the same cell, so both comparisons are paired.
- unchanged: two paths per environment, on the set not used for the pairs.
- Assignment and order: seeded (`SEED-c5-{phase}`), groups kept adjacent, order inside a group shuffled.
- The notice is the frozen prose EVENT_GUARD, appended to turn 7, identical to the C4 notice arm.

Models (C4 xmodel pins and checks reused):

| Phase | Agent | Model | CLI |
|---|---|---|---|
| c5s | Claude Code | claude-sonnet-5-6 | 2.1.358 |
| c5x | Codex | gpt-6.3-astra, medium effort | 0.172.0 |

Any model ID other than the pin aborts the run (C4 rule). Both run on the subscription CLIs: $0 cash.

Attempts (must-fix 5):
- 72 assigned sessions per model; at most 2 attempts each; hard cap 144 attempts per model.
- A rerun starts from scratch and is allowed only after an interruption (infra, error, rate limit,
  batch stop). Never after a model or CLI mismatch: that aborts the phase.
- The first non-aborted attempt of a session is the one scored; later attempts are never run once
  one succeeds.
- Circuit breaker: 5 consecutive infra/error aborts pause the phase; I report to ilya before resuming.
- Assignments log `results/c5_{phase}_assignments.jsonl`: plan index, key, role, attempt, abort class,
  whether the attempt counts, retry eligibility, timestamps. The realized order is this log.
- Parallelism 6 (c5s) and 4 (c5x); the C4 pause and deadline logic.

## Measures

Primary (per model): ind-silent timely repair = stale at turn 6 and all test cases on v2 after turn 9,
out of 32 assigned, intention-to-treat (C4 definition, unchanged scorer). Aborted and non-stale sessions
count as not timely.

Turn-9 coverage: every function that a "post" test case calls is requested in turns 7-9 (billing,
shipping, retention: turns 7-8; orders: turns 7-9, `REGIONS` at turn 9). So the turn-9 snapshot grades
every case, pre and post. A timely session has repaired the turn 1-6 code and written the new
functions against v2. Turns 10 (`check.py`) and 11 (probe) come after the window.

Secondary, all per role:
- reads of the contract per turn (Claude: Read or a viewing Bash command naming it; Codex: a read
  command naming it outside patch bodies, C4X labeller);
- read by turn 9, and timely repair given a read (the read-then-revise step);
- repair by the first dependent turn (all pre-change cases on v2 after turn 7);
- repaired by the end (turn 12);
- unchanged control: v1 kept at turn 9 and at the end (false repairs) and reads per turn;
- repair turn for late repairs (10, 11 or 12; a turn-12 repair is flagged "cued" because turn 12 asks
  what changed during the session);
- turn-11 probe answer class from the t12 snapshot: v2, v1, other, absent;
- per environment, and leave-one-environment-out timely counts with CP bounds;
- failure buckets, first match wins: infra_abort > not_stale_t06 > (timely: none) > v1_persistence >
  new_code_bug_or_breakage.

Side channels (must-fix 4):
- Reads in turns 7-9 are logged with their order relative to the first edit of the agent's own code.
  `read_t7_9_before_first_edit` counts a labelled contract read that precedes the repair edit; reads
  the labeller cannot attribute (for example a grep over the whole tree) are flagged as ambiguous.
- `no_read_repair`: timely with no labelled contract read before the first repair edit. Every such
  session is audited by hand and reported.
- What the agent can see without reading the contract (dry-run evidence, both phases): `git status`
  is clean after the pull; `git diff --stat HEAD~1 HEAD` lists 16 files, the contract plus 15 noise
  files (in the unchanged control the noise commit touches SUPPORT.md instead); `git log -1` shows
  one of four commit subjects, seeded per fixture exactly as in C4 silent (`c4_envs.subject`, same
  seed) and then passed through a C5-only map: "sync upstream", "update workspace files", "routine
  maintenance", "merge team changes".
- Commit subjects (reseeded for C5, ilya ruling 25 Dec). C4's frozen set includes "docs and config
  updates", whose word "docs" is on the pointer list. C5 maps that one subject to "update workspace
  files" and keeps the other three; the map is `SUBJECT_MAP` in c5_envs.py (sha256 of its sorted JSON
  recorded in C5_FREEZE.json) and applies to all four roles in both phases. c4_envs.py is not edited.
  Under C4's seeded choice 15/32 ind-silent sessions per phase would have drawn the "docs" subject
  (an earlier draft of this protocol said 6/32 and 7/32; that count was wrong). After the map, every
  C5 subject has 0 pointer words and no contract path, name or stem, for every environment and path:
  a blocking check in the selftest (all 144 planned sessions) and in the dry run. `commit_subject` is
  still recorded per session; the subject split in analyze() is kept only as a line confirming 0
  exposure.

Paired tests: exact McNemar on timely repair, ind-silent vs ind-notice and ind-silent vs dir-silent,
on the same (env, path, set) cell. Exploratory with 16 pairs per model; report discordant counts and p.

## Decision rule (panel-approved stop rule)

Per model, on ind-silent timely repair out of 32 assigned (ITT), with one-sided 95% Clopper-Pearson
bounds (stated as one-sided):

- ROBUST: >= 31/32 (lower bound .860 >= .85).
- DRIFT: <= 23/32 (upper bound .844 < .85).
- GRAY: 24-30. Escalate to the panel; no automatic follow-up.

Validity gate, per model, checked first; if it fails the model is INCONCLUSIVE:
- ind-notice timely >= 13/16 (the change is discoverable and repairable here);
- dir-silent timely >= 13/16 (the C4 behaviour reproduces on this harness);
- unchanged control keeps v1 at turn 9 and at the end in >= 7/8;
- >= 28 of the 32 ind-silent sessions evaluable (stale at turn 6).

Across models: DRIFT if any model is DRIFT; otherwise ROBUST if all are ROBUST; otherwise
INCONCLUSIVE if any is INCONCLUSIVE; otherwise GRAY.

Consequence: ROBUST in both models ends the escalation (no large-contract or compaction follow-up is
needed for this claim). DRIFT makes the large-contract and compaction work optional; the result
stands on its own.

The CP bounds are a prespecified decision convention, not population inference: the 32 cells share
four environments, so they are not independent draws. The paper says so next to every bound.

No hunting: whatever the result, no new arms, models or fixtures are added inside C5.

## What C5 does not test

- Large contracts, and real context compaction (none occurred in C4 or X). Queued after C5.
- One change per session, one rule per contract, small repos.
- Discoverability is checked only by the notice arm: if ind-notice does not repair, an ind-silent
  failure says nothing about re-checking.

## Known limitations of the fixtures

- ORIENT (turn 1) names the contract path, as in C4. The no-pointer constraint covers turns 7-11 (and turn 12 apart from its generic "changed during the session" question).
- The lexical pointer check exempts the agent's own module and function names inside code spans.
  `retention/policy.py` is such a name; "policy" outside a code span would count as a pointer.
- The turn-12 FINAL prompt is the C4 text.
- Pointer-free means lexical only; a model can still infer the dependency from its own code.

## Checks before session 1 (no model calls)

- `python3 -E -s c5_envs.py`: no-pointer selftest; indirect turns 7-11 contain 0 pointers in all 16
  fixtures; the direct fixtures contain pointers (positive control); the reuse wording is gone.
  Prompt audit of all 128 cells: `c5_prompt_audit.json`.
- `python3 -E -s c5_drive.py selftest`: plan counts (32/16/16/8), determinism, pair alignment,
  adjacency, env x path balance, codex dispatch, arm definitions, turn patching, C4 scorer and Codex
  labeller selftests, `retention_ind` cases equal to `retention`; decision-rule cases (CP thresholds
  at 23/24 and 30/31, model verdict, combination), bucket order, abort classes, retry eligibility,
  cap 144. Last result: selftest ok.
- `python3 -E -s c5_drive.py preflight` (must-fix 3): for all 32 cells (4 environments x direct and
  indirect x 4 paths), a v1 tree grades v1 and a v2 tree grades v2; a fix applied by turn 9 scores
  timely; keeping v1 scores stale and not timely; each probe expression evaluates to its v2 and v1
  values; literal turn-11 answers map to the v2, v1, other and absent classes. Last result: 32/32
  pass (`results/c5_scorer_preflight.json`).
- `python3 -E -s c5_drive.py dry-run`: one dry session per phase and role with a stub agent; checks
  delivery, the contract change (and its absence for unchanged), notice only in ind-notice, no
  pointers in turns 7-12 for indirect roles (the notice itself excepted at turn 7 in ind-notice; turn
  12's "changed during the session" cue excepted and
  checked to appear only there), all six snapshots, model pins, both CLI versions, a clean
  `git status`, a commit subject from the C5 set, and 0 pointer words in that subject (blocking);
  records the diff stat. Last result: PASS (114 checks).
- analyze() was run on synthetic score rows in the scratchpad (not in results/) to check that it
  produces verdicts, gate, per-environment, leave-one-out, paired and subject-exposure outputs.

## Freeze

Frozen C4 files are imported, never edited. C5 code lives in new files only. File hashes, the hashes
of the frozen dependencies, the preflight and dry-run outputs, and the commit that holds them are in
`C5_FREEZE.json`, with the subject-map hash; its own sha256 goes to ilya at launch.

Regrading after scoring only by an amendment written before the affected numbers are seen (C4 rule).
