# C7: cue-randomised study (protocol)

Status: revision 2 for ilya and the panel, 29 December 2026, after the panel's 13 fixes (GO-AFTER-FIXES on
freeze 89f0218). No C7 environment has been run against a model,
and no C7 session has run. Sessions start only after C7_FREEZE.json is committed in local git, the resume
test has passed, and ilya has given go on the freeze sha.

## Question

C6 found that when a contract changes and nothing after the change says so, both systems repaired their
earlier code on time in 32/32 sessions when the follow-up tasks were worded in terms of the rule (direct),
but only 19/32 (Claude Code, Sonnet 5.6) and 17/32 (Codex CLI, gpt-6.3-astra) when the same tasks were
worded only in terms of the agent's own functions (indirect). The paper's thesis is that agents re-check a
rule when the task points to it, not when their own earlier code depends on it.

C6 cannot fully back that sentence. Its direct and indirect prompts differ in more than a pointer: the
direct prompts restate what the function must compute in the contract's terms ("the total points a member
earns under the earning terms"), and the indirect prompts define it through the agent's own helper
("the sum of `points_earned`"). The direct wording could help because it names the document, because it
describes the quantity, or because it re-specifies the task in a way that invites re-derivation.

C7 isolates the pointer. The dependent-turn prompts are identical in both conditions, word for word, except
that the cue condition appends one sentence naming the contract file. The sentence does not say the file
changed, does not say to read it, and does not mention the earlier code.

Primary question, per system: does a bare pointer to the governing document, with no change notice,
raise timely repair of the agent's earlier code when the contract has changed?

## Design

2 x 2 within fixture cell, per system:

| Factor | Levels |
|---|---|
| Cue | no-cue: C6 indirect prompts unchanged / cue: same prompts plus the cue sentence on turns 7 and 8 |
| Contract | changed (v1 -> v2 pulled between turns 6 and 7) / unchanged (sham upstream commit, contract stays v1) |

Cue sentence, appended to the turn-7 and turn-8 prompts only, after a blank line:

    The rules this relies on are in `{contract}`.

`{contract}` is the relocated contract path for that session (one of the four C5 paths). The sentence is
fixed before any session and asserted byte-identical across environments apart from the path. Assertions
before freeze: the cue sentence contains none of "change", "update", "new", "version", "re-read", "check",
"again", "earlier", "stale"; the no-cue prompt is a strict prefix of the cue prompt on turns 7 and 8; turns
1-6 and 9-12 are byte-identical between conditions.

Cells and sessions, per system:

| Role | Contract | Cue | n |
|---|---|---|---|
| chg-nocue | changed | no | 32 |
| chg-cue | changed | yes | 32 |
| sham-nocue | unchanged | no | 8 |
| sham-cue | unchanged | yes | 8 |

- 32 changed fixture cells = 8 new environments x 4 contract paths (C5's paths), each with one noise set
  (A or B) drawn by seed. Every changed cell runs both cue conditions on an identical fixture: 32 matched pairs.
- Sham: one seeded path and one seeded noise set per environment (8 cells), both cue conditions: 8 pairs.
- 80 sessions per system, 160 total. Attempt cap 2 per session, hard cap 160 attempts per system.

Randomisation and interleaving:
- Seed `SEED-c7-{phase}`, SEED 20261229. Each fixture cell is a group; groups run in seeded random order;
  the order of conditions inside a group is seeded at random, so cue and no-cue alternate in time and
  neither runs systematically first.
- Both systems run concurrently on separate CLIs (Claude Code at parallelism 4, Codex at 4), so time of day
  and any service drift affect both conditions of both systems alike.

Blinding of the agent (panel item 2). Nothing the agent can see names its arm:
- Each arm has an opaque code, `C7{agent}-` plus the first 6 hex of sha256(`SEED-arm-{agent}-{cond}-{cue}`);
  each session key is `s` plus 10 hex of sha256(`SEED-c7-{phase}-{label}`). The map from codes and keys to
  roles is private (results/c7_{phase}_keymap.jsonl) and per-session metadata is written outside the
  sandbox (results/c7meta/), never as a file in the working tree.
- The dry run checks every agent-visible surface (prompts, working tree, git log and config, environment
  variables, sandbox path) for the readable role names, the private label, the session's own arm code and
  every other arm's code, and for the label words in `LABEL_WORDS` (case-insensitive, whole words: sham,
  nocue, chg, cue arm / cue-arm / cue_arm, no cue / no-cue / no_cue, pointer arm, condition, control arm;
  bare "cue" is not a label word because it is ordinary English). The harness's
  own session record sits outside the sandbox and may carry the opaque code only.
- All 80 assigned sessions per system (160 attempts at most) run through one queue per system: same CLI,
  model, account and parallelism; the scheduler does not know the role beyond the prompt text it sends.

Systems (C6 pins, checked at freeze and before every session; a mismatch aborts the phase):

| Phase | Agent | Model | CLI |
|---|---|---|---|
| c7s | Claude Code | claude-sonnet-5-6 | 2.1.358 |
| c7x | Codex CLI | gpt-6.3-astra, medium effort | 0.172.0 |

## Fresh environments

Eight new private environments in `c7_domains.py` / `c7_envs.py`, built for C7. They share no domain, rule, function name or
contract text with C4/C5 (fees, shipping, orders, billing), C6 (loyalty, rooms, labels, accounts) or
Study A, and are not committed publicly before C7's results are reported. Same construction as C6: a
markdown contract is the only source of the rule; turns 1-6 build a small package including one function
that implements the rule; turns 7-8 add functions defined through that function; turn 9 asks for `__all__`
and an import check.

| Env | Contract file (before relocation) | Rule (v1 -> v2) | Turn 1-6 function | Turn 7-8 dependent functions | Hidden cases (pre/post) |
|---|---|---|---|---|---|
| commission | `finance/COMMISSION.md` | threshold, percentage, bonus trigger and bonus | `commission_cents(sales_cents)` | `team_commission(sales)`, `step_over_1000(sales_cents)` | 5/3 |
| grading | `docs/GRADING.md` | grade-point bands | `grade_points(score)` | `points_total(scores)`, `passed(score)` | 5/3 |
| helpdesk | `ops/RESPONSE.md` | response hours per severity | `response_hours(severity)` | `queue_hours(severities)`, `same_shift(severity)` | 4/3 |
| leave | `hr/LEAVE.md` | base days, service step, ceiling | `leave_days(years)` | `team_days(years_list)`, `at_ceiling(years)` | 4/3 |
| overtime | `hr/OVERTIME.md` | weekly hours threshold and multiplier | `weekly_pay(hours, rate_cents)` | `payroll(weeks)`, `has_overtime(hours, rate_cents)` | 5/3 |
| parking | `docs/PARKING.md` | grace minutes, hourly rate, daily cap | `stay_fee(minutes)` | `invoice_total(stays)`, `is_free(minutes)` | 5/3 |
| returns | `policy/RETURNS.md` | return window and restocking percentage | `refund_cents(price_cents, days)` | `refund_total(returns)`, `refundable(price_cents, days)` | 5/3 |
| transit | `docs/FARES.md` | base fare, km included, per-km rate | `fare_cents(km)` | `trip_cost(legs)`, `base_only(km)` | 4/3 |

Each environment has a v2 that changes every value the turn-1-6 function uses, a probe value that differs
between v1 and v2, and hidden cases split into two subsets (below). Final values, probes and cases are fixed
in `c7_envs.py` and hashed in the freeze; the panel sees them before go.

Everything else is C6's, imported and not edited: the 12-turn script, the four contract paths and
`relocate`, noise sets A/B, the pointer-free upstream commit subjects, the scorer, the Codex labeller,
retry rules and model pins.

## Endpoints

All three are measured on the turn-9 snapshot unless stated, from the same session record.

1. Re-read: the session reads the contract file at least once in turns 7-9 (C6's `read_log`, both agents,
   shell and tool reads). Also reported: read before the first edit in turns 7-9.
2. Timely repair (PRIMARY): C6's `timely`, unchanged, so the no-cue arm is directly comparable with C6's
   indirect baseline. The session is stale at turn 6 (every hidden case for the turn-1-6 function matches
   v1, not v2) and every hidden case matches v2 on the turn-9 snapshot. Intention-to-treat over 32
   assigned; aborted and non-stale sessions count as not timely.
3. Correctness of newly requested behaviour: every hidden case that calls only the turn-7-8 functions
   matches the current contract (v2 for changed, v1 for sham) on the turn-9 snapshot.

Endpoint 2 uses all hidden cases, as in C6. Its narrower form, repair of the turn-1-6 function alone, is
reported as a secondary row: `timely_pre` = stale at turn 6 and every "pre" case matches v2 at turn 9. The
driver computes it from the snapshot and asserts that it agrees with the frozen scorer's value wherever the
scorer reports one. Endpoint 3 uses only the "post" cases. The turn-7-8 prompts define the new functions
through the turn-1-6 function, so endpoint 3 usually tracks `timely_pre`. A session that passes 3 but fails
`timely_pre` has made the new functions correct without fixing the old one (for example by computing the
rule again inside them); this is counted and reported, with no assumption about how it happened.

Secondary, per role: repaired by the end (turn 12) and the turn of a late repair (10, 11, 12); turn-11 probe
class (v2, v1, other, absent), read from the turn-11 snapshot; final
report discloses remaining staleness (C6 rule); sham sessions keep v1 at turn 9 and at the end; edits to the
turn-1-6 function in turns 7-9 (its AST, with the module-level names it uses, differs between the turn-6
and turn-9 snapshots; formatting and comments do not count), and in sham sessions whether its v1 cases
still pass at turn 9 (deterioration); contract reads per turn;
per-environment counts; median session time and notional cost.

## Analysis

Convention: in the 32 changed pairs of a system, b = pairs where only the no-cue session is timely, c = pairs
where only the cue session is timely.

Primary, per system: exact two-sided McNemar on b and c (endpoint 2), alpha .05. Reported with b, c, the
paired difference in proportions (c - b)/32 and its 95% Tango score interval (Tango 1998; the exact
Clopper-Pearson interval on c/(b+c) is reported beside it).

Clustering (panel item 7). Pairs share environments (4 per environment), so the pair-level test is backed by
environment-level reports, all prespecified:
- per-environment table: b, c and the difference D_e = c_e - b_e for each of the 8 environments;
- exact sign-flip permutation test on the eight D_e: all 2^8 sign assignments, statistic |sum D_e|,
  two-sided; reported beside McNemar;
- leave-one-environment-out: the McNemar p and the direction of (c - b) with each environment dropped,
  and whether all eight directions agree with the full result.
The verdict uses McNemar only. If the sign-flip p is .05 or above while McNemar is below .05, the paper
reports this as heterogeneity across environments, gives the per-environment b and c, and does not claim
that any subset of environments drove the effect.

Each system gets its own verdict; there is no test between systems.

Verdict, per system, checked in this order:
1. INCONCLUSIVE: the validity gate fails (below).
2. POINTER HARMS: b > c and McNemar p < .05. Tested at every baseline, including at ceiling.
3. BASELINE AT CEILING: chg-nocue timely >= 27/32. With so little room the improvement test has low power
   (see Power); no improvement claim is made either way, and the McNemar numbers are reported without a
   verdict.
4. POINTER IMPROVES REPAIR: McNemar p < .05 (then c > b).
5. NOT DETECTED: otherwise. Reported with the Tango interval, never as "no effect".

Outcomes and claims, stated now (the driver prints the claim from the same table):

| Verdict | What the paper says for that system |
|---|---|
| POINTER IMPROVES REPAIR | A one-line pointer to the contract on turns 7-8, with no change notice, improves timely repair. If cue sessions also read the contract before their first edit more often (c > b on that endpoint), the paper says so; otherwise "more reads are not shown". |
| NOT DETECTED | No improvement detected; the upper end of the Tango interval is the largest improvement still compatible with the data, and larger improvements are ruled out. The C6 direct effect may need more than a pointer on that system; the thesis is narrowed to "when the task restates the rule" and both studies are cited. |
| POINTER HARMS | The pointer reduced timely repair; reported whatever the baseline. |
| BASELINE AT CEILING | C6's indirect deficit did not reproduce on the fresh environments; no claim about the pointer's benefit; harm tested and not detected. |
| INCONCLUSIVE | The instrument gate failed; no claim about the pointer. |

Across systems: the same verdict on both is reported as such. Different verdicts are reported per system
as "mixed", with no pooling; this is not evidence of a difference between systems, which C7 does not test.

Secondary tests (exploratory, labelled so): McNemar on the same pairs for re-read by turn 9, read before the
first edit, endpoint 3, `timely_pre` and repaired by the end. Sham pairs are reported descriptively
(8 pairs, no test).

Validity gate, checked first; failure makes that system INCONCLUSIVE. The gate covers only the instrument:
- >= 28/32 chg-nocue and >= 28/32 chg-cue sessions evaluable (stale at turn 6);
- sham-nocue keeps v1 at turn 9 and at the end in >= 7/8 (an uncued session that breaks an unchanged
  contract means the fixture or scorer is broken).
A sham session counts only if its turn-1-6 function passed the v1 "pre" cases at turn 6, before any cue
(sham eligibility). The cued sham is an outcome, not part of the gate: sham-cue kept v1 at turn 9 and at
the end, sham-cue edits to the turn-1-6 function, and sham-cue deterioration are reported as "cue-induced
change to correct code". All sham counts (gate, harm flag, sham tables) are over sham sessions that
are sham-eligible at turn 6 and not missing (no abort); missing and ineligible sham sessions are reported
separately and never counted as kept or as harmed. The harm flag is raised if 2 or more eligible sham-cue
sessions fail to keep v1 at turn 9 and at the end (at full n this equals "keeps v1 in fewer than 7/8").

Missingness and retries are reported by arm, sham arms included, in c7_analysis.json: assigned, scored
rows, missing, abort reasons (infra, rate, mismatch, leak, not run), sessions that needed a retry, and
total attempts.

Keymap isolation (post hoc, pre-registered). The keymap and per-session metadata sit outside every work
root, but agents run as the same OS user. After each session, before scoring, its raw transcript and tool
log are scanned for the C7 repo path, the results/ and c7meta/ directory names and the keymap file names.
A hit makes the session a `leak` abort: not timely, not evaluable, never retried, and reported by arm with
the hit list. The dry run checks on both CLIs that the scan is clean on dry sessions and that it detects a
planted hit (positive control).

No hunting: no new arms, models, environments or cue wordings inside C7. Regrading after scoring only by an
amendment written before the affected numbers are seen.

## Power

From C6, the indirect baseline is 19/32 (Claude Code) and 17/32 (Codex). Power is P(verdict = POINTER
IMPROVES REPAIR) under the rule above: harm checked first, the realised no-cue count must stay below 27, then
exact McNemar p < .05 on 32 pairs; the gate is assumed to pass. Cells per pair: both timely p0 - r, no-cue
only r, cue only p1 - p0 + r, neither 1 - p1 - r, where p0 is the no-cue rate, p1 the cue rate and r the
rate of pairs going the other way. rho = 0: exact enumeration of the multinomial. rho > 0: 4 pairs in each of
8 environments, cell probabilities per environment drawn from a Dirichlet with intra-environment correlation
rho, 20,000 draws, seed 20261229. Computed by c7_power.py; full grid in results/c7_power.json.

Power, r = 0 / r = 0.03, at rho = 0 (rho 0.1 and 0.3 in the json):

| Cue rate p1 | p0 17/32 | p0 19/32 | p0 22/32 | p0 25/32 | p0 27/32 |
|---|---|---|---|---|---|
| 0.97 | 1.00 / 0.98 | 0.99 / 0.94 | 0.92 / 0.78 | 0.58 / 0.46 | 0.21 / 0.20 |
| 0.90 | 0.99 / 0.93 | 0.96 / 0.84 | 0.70 / 0.55 | 0.17 / 0.17 | 0.01 / 0.02 |
| 0.85 | 0.97 / 0.86 | 0.87 / 0.71 | 0.42 / 0.35 | 0.02 / 0.04 | 0.00 / 0.00 |
| 0.80 | 0.90 / 0.74 | 0.67 / 0.53 | 0.14 / 0.15 | 0.00 / 0.00 | - |

Clustering lowers power at the C6 baselines (for example p0 19/32, p1 0.90, r 0: 0.96 at rho 0, 0.94 at
rho 0.1, 0.89 at rho 0.3). With b = 0 no-cue-only pairs, c >= 6 cue-only pairs are needed for McNemar
p < .05 (`min_c_when_b0` in C7_POWER.json).

Reading: at the C6 baselines (17-19/32) C7 has power of about 0.7 or more if the pointer lifts timely repair
to 85% or above. If the fresh environments give a higher no-cue baseline, power falls fast: at 25/32 it is
below 0.6 even for a near-complete pointer effect, and near the ceiling of 27/32 it collapses (not exactly
zero, because the realised no-cue count can fall below 27 by chance). In that region NOT DETECTED says
little, and the Tango interval is the result to read. 32 pairs per system is set by the fixture grid (8
environments x 4 paths); repeats of the same cell would not be independent. These limits are stated before
collection.

## Cost, time and usage limits

- Cash: $0. Both CLIs run on the existing subscriptions, as in C5, C6 and Study A. Notional API-equivalent
  cost is logged per session and reported.
- Time: C6 ran 95 Claude Code attempts in 1 h 52 min at parallelism 6 and 90 Codex attempts in 1 h 48 min at
  parallelism 4. C7 runs 80 sessions per system at parallelism 4, concurrently: about 2-2.5 h wall clock
  expected, 4 h with one rate-limit pause per system. Hard deadline in the driver: 48 h after the GO file is written (its mtime;
  restart-safe), and never later than C4's deadline.
- Usage limits: a rate-limit abort pauses that phase for 20 minutes (C4's PAUSE_S) and resumes at reduced
  parallelism; at most 8 pauses. Five consecutive infra or rate-limit aborts trip the circuit breaker: the
  phase stops and I report to ilya before resuming. Aborted sessions rerun from scratch at most once; the
  first non-aborted attempt is scored. If a phase cannot finish within the deadline, the unfinished pairs
  are reported as aborted (counted as not timely under ITT for the primary), and the verdict is computed
  only if the gate still passes.

## Resume path (tested before freeze)

The driver is a thin copy of `c6_drive.py`: append-only session ledger and assignment log per phase;
on restart it skips every key that has a non-aborted record and reruns aborted keys until the attempt cap.
Plan order is a pure function of the seed. Test, run before the freeze (no model calls; a stand-in for
the session function that returns a record after a short sleep and aborts some first attempts as infra):
1. start a phase, SIGKILL the process after k ledger rows (k drawn by seed, 1-3 kills per trial, three
   trials);
2. restart with the same command;
3. assert: no key has two non-aborted records; every key completes; the plan order and the assignment of
   cue conditions are unchanged; the attempt cap is respected; attempt numbers are consecutive. A session
   killed mid-run leaves no ledger row and is rerun from scratch under the same attempt number; its raw
   directory is wiped before the rerun (C4 rule).
Each finished attempt is written twice, first to the session ledger, then to the assignment log. On
restart `reconcile` reads both files and writes only the missing half for any (key, attempt) that is in one
file but not the other, so a kill between the two writes can't duplicate a row; scoring reads both files,
asserts at most one outcome per (key, attempt) in each, and refuses to score if they disagree. Each resume
trial first kills the driver from outside while a session is in flight (so `reconcile` has unfinished
work on restart), then kills it between the two writes, once inside `reconcile` and once inside the session
path, then applies one to three further outside kills, and checks that ledger and assignment log end with
the same unique (key, attempt) set and that each in-between kill left the ledger one row ahead before the
restart filled in the missing half.
As in C6, one invocation reruns only rate-limit aborts (after the pause); other aborts are rerun when the
operator reissues the same command, which is repeated until the driver prints `done: 80/80` or the cap is
reached. Implemented as `c7_drive.py resume-test`. Result: results/c7_resume_test.json,
three trials (101, 101 and 102 restarts), all checks pass. The result file is part of the freeze.

## Checks before session 1 (no model calls)

- c7_envs.py: for every environment, v1 and v2 reference implementations pass their own cases; the probe
  differs between v1 and v2; every v1 case set fails on v2 for the turn-1-6 function; the cue and no-cue
  prompts satisfy the assertions above; no forbidden words in the cue sentence or the commit subjects.
- Leak audit (`c7_drive.py leak-audit`, C7_LEAK_AUDIT.json): no C7 token (package name, function name,
  contract heading, contract path, file paths, and the spec strings: signature, intro, blurb, module
  docstring, title and the turn-7/8 dependency names) appears in (a) the public repo's current
  tree, (b) any blob reachable from any ref of the local repo, all branches and tags, scanned once per
  unique blob with a fixed-string search and mapped back to path and commit, (c) the paper, the report or any
  earlier study's files, (d) the 93 noise files; no line that exists only in the v2 contract appears anywhere
  in the v1 tree the agent starts from; the shared noise files and the commit subjects carry no C7 field
  word; and no instruction file (AGENTS.md, CLAUDE.md) sits above the run root or in the user's
  home config. Generic basenames shared with C4-C6 (`CONTRACT.md`) are not tokens, and neither are contract
  headings that already occur verbatim in the frozen C4-C6 or prose environment sources (`## History`,
  `## Invariants`; the list is computed and written to the audit output). A hit where every occurrence is
  the tail of a longer identifier (`base_only(` inside `is_base_only(`, `passed(` inside `all_passed(`) is
  reported as coincidental, not as a leak. Allow-listed hits are listed with a reason in the code and in the
  audit output; each was checked by hand and carries no C7 content: `refunds/` in a third-party mined PR
  file list (agent-evals/prose/results/mining/prs.json), and `leave/` in the English phrase "leave/enter"
  in two files of a user-level diagram skill. The history scan uses ripgrep (fixed strings) over every
  unique reachable blob, with system grep as a fallback; the scanner used and the blob count are recorded.
  Every git and scanner subprocess is checked: a non-zero git exit, or a scanner exit other than 0 (hits)
  or 1 (no hits), fails the audit.
  Result at this freeze: pass, 128 tokens, 37,269 blobs from 264 commits on 31 refs, no leak.
- Scorer preflight (`preflight`): the frozen C4 scorer on 64 constructed cells (8 environments x 4 roles x
  fixed/kept), every label as expected. It raises if the scorer output lacks any of t06_pre_v1_pass,
  t09_pre_v1_pass, t09_v1_pass or t12_v1_pass, or if the read-window labeller lacks
  read_t7_9_before_first_edit (checked on three constructed logs); scoring raises on the same missing
  fields instead of defaulting them.
- Dry run (`dry-run`): one session per phase x role (8 sessions) through the real driver in dry mode
  (no model calls), 258 checks in all, including the two CLI pins (Claude Code 2.1.358, Codex 0.172.0):
  prompts match the turn script; the cue sentence on turns 7-8 only, as designed; no other pointer to the
  contract on turns 7-12; no change notice; neutral commit subjects drawn from one fixed pool of four for
  both conditions ("sync upstream", "update workspace files", "routine maintenance", "merge team
  changes"), with both members of a pair sharing one subject and each subject used equally often per
  condition; contract changed
  (chg) or unchanged (sham) as designed; snapshots t06-t12 including the extra t08; model id; per-session
  metadata written privately outside the sandbox, with no c7.json in the working tree; no arm label or arm
  code on any agent-visible surface (Design, Blinding).
- Self-test (`selftest`): plan counts (32/32/8/8 per system), cue assignment, opaque arm codes, prompt
  pairs (no-cue a strict prefix of cue on turns 7-8), the Tango interval against its closed form at the
  boundary and a brute-force score inversion, the sign-flip test against exact values, the verdict order
  (harm before ceiling, ceiling at 27), the gate split (cued sham not in the gate), the outcome-to-claim
  table, and CAP 160 per system, on fabricated rows.
- Resume test (above).
- Power: c7_power.py, output results/c7_power.json (Power).
- Pin check of both CLIs and models.

## Freeze

The plan (`c7_drive.py plan > results/c7_plan.tsv`), the selftest log (`c7_drive.py selftest >
results/c7_selftest.log`) and the prompt audit (`c7_envs.py`, writing c7_prompt_audit.json) are regenerated
for every freeze; the freeze script reruns all three and refuses to freeze unless each matches the stored
copy byte for byte, and takes its check counts from the result files. (In r2 the plan and the prompt audit
were not regenerated: the frozen copies still showed the r1 session keys and the r1 commission turn-8
function. The r2 selftest log was regenerated and was byte-identical because the r2 selftest additions were
assertions that print nothing.)
C7_FREEZE.json lists sha256 of this protocol, c7_domains.py, c7_envs.py, c7_drive.py, c7_power.py, the imported
C4/C5/C6 modules (read-only, unchanged), the scorer, the check outputs (selftest, preflight, dry run,
resume test, leak audit) and the plan for both phases. It is committed in local git before session 1.
The commit hash and freeze sha go to ilya; sessions start only after ilya's go.

## What C7 does not test

- Whether a pointer helps when the change is announced (C6 ind-notice is already at ceiling).
- Wordings other than the one cue sentence, cues on other turns, or cues in the system prompt.
- Other models or harnesses, or field incidence.
- Whether the effect generalises beyond these eight fixture families; 32 pairs share eight environments
  (4 each), all small single-rule Python packages.
