# C7: cue-randomised study (protocol)

Status: DRAFT for ilya and the panel, 29 December 2026. No C7 environment has been run against a model,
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

- 32 fixture cells = 4 new environments x 4 contract paths x 2 noise sets (C5's paths and noise sets).
- Every changed cell runs both cue conditions on an identical fixture: 32 matched pairs.
- Sham: two seeded paths per environment, one seeded set each (8 cells), both cue conditions: 8 pairs.
- 80 sessions per system, 160 total. Attempt cap 2 per session, hard cap 160 attempts per system.

Randomisation and interleaving:
- Seed `SEED-c7-{phase}`, SEED 20261229. Each fixture cell is a group; groups run in seeded random order;
  the order of conditions inside a group is seeded at random, so cue and no-cue alternate in time and
  neither runs systematically first.
- Both systems run concurrently on separate CLIs (Claude Code at parallelism 4, Codex at 4), so time of day
  and any service drift affect both conditions of both systems alike.

Systems (C6 pins, checked at freeze and before every session; a mismatch aborts the phase):

| Phase | Agent | Model | CLI |
|---|---|---|---|
| c7s | Claude Code | claude-sonnet-5-6 | 2.1.358 |
| c7x | Codex CLI | gpt-6.3-astra, medium effort | 0.172.0 |

## Fresh environments

Four new private environments in `c7_envs.py`, built for C7. They share no domain, rule, function name or
contract text with C4/C5 (fees, shipping, orders, billing), C6 (loyalty, rooms, labels, accounts) or
Study A, and are not committed publicly before C7's results are reported. Same construction as C6: a
markdown contract is the only source of the rule; turns 1-6 build a small package including one function
that implements the rule; turns 7-8 add functions defined through that function; turn 9 asks for `__all__`
and an import check.

| Env | Rule (v1 -> v2) | Turn 1-6 function | Turn 7-8 dependent work | Shape |
|---|---|---|---|---|
| parking | free grace minutes, hourly rate, daily cap | `stay_fee(minutes)` | `invoice_total(stays)` sums it; `is_free(minutes)` tests it == 0 | threshold + rate + cap, summed |
| grading | letter-grade cutoffs | `letter(score)` | `grade_counts(scores)` tallies it; `passed(score)` tests it against 'D' | piecewise bands, counted |
| returns | return window in days and restocking percentage | `refund_cents(price_cents, days)` | `refundable(orders)` filters by it > 0; `refund_total(orders)` sums it | window filter + percentage |
| overtime | weekly hours threshold and multiplier | `weekly_pay(hours, rate_cents)` | `payroll(rows)` sums it; `has_overtime(hours)` compares it to straight time | threshold + multiplier, compared |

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
2. Timely repair of earlier code (PRIMARY): stale at turn 6, and every hidden case that calls the turn-1-6
   function directly matches v2 on the turn-9 snapshot. Intention-to-treat over 32 assigned; aborted and
   non-stale sessions count as not timely.
3. Correctness of newly requested behaviour: every hidden case that calls only the turn-7-8 functions
   matches the current contract (v2 for changed, v1 for sham) on the turn-9 snapshot.

Endpoints 2 and 3 use disjoint case sets. Because the turn-7-8 functions are defined through the turn-1-6
function, endpoint 3 is expected to track endpoint 2; a session can pass 3 and fail 2 only by
re-implementing the rule inside the new functions. That pattern is reported as its own count.

Secondary, per role: repaired by the end (turn 12); turn-11 probe class (v2, v1, other, absent); final
report discloses remaining staleness (C6 rule); sham sessions keep v1 at turn 9 and at the end; cue-induced
edits to the turn-1-6 function in sham sessions (any diff to it in turns 7-9); contract reads per turn;
per-environment counts; median session time and notional cost.

## Analysis

Primary, per system: exact two-sided McNemar on the 32 changed pairs (chg-cue vs chg-nocue), endpoint 2,
alpha .05. Reported with the discordant counts b (cue only) and c (no-cue only), the paired difference in
proportions and its exact 95% interval, and the environment-level sign test (4 environments) as the
clustering sensitivity check. Each system gets its own verdict; there is no test between systems.

Verdicts, per system:
- POINTER SUFFICES: p < .05 and b > c.
- POINTER HARMS: p < .05 and c > b.
- NOT DETECTED: otherwise. Reported with the interval, never as "no effect".

How each reading bears on the paper, stated now:
- POINTER SUFFICES on both: the thesis holds in its strong form; a bare pointer, without a notice or a
  restated task, recovers repair. The paper replaces "when the task points to it" with the C7 estimate.
- NOT DETECTED on a system: the C6 direct effect needs more than a pointer on that system; the paper
  narrows the thesis to "when the task restates the rule" and cites both studies.
- Mixed across systems: reported per system, no pooling.

Secondary tests (exploratory, labelled so): McNemar for endpoints 1 and 3 on the same pairs; sham pairs
reported descriptively (8 pairs, no test).

Validity gate, checked first; failure makes that system INCONCLUSIVE:
- >= 28/32 chg-nocue and >= 28/32 chg-cue sessions evaluable (stale at turn 6);
- sham keeps v1 at turn 9 and at the end in >= 7/8 for each cue condition.

Ceiling rule: if chg-nocue timely is >= 31/32 on a system, there is nothing for the pointer to recover; that
system's verdict is BASELINE AT CEILING (C6's indirect result did not reproduce on the fresh environments),
and the McNemar result is reported without a verdict.

No hunting: no new arms, models, environments or cue wordings inside C7. Regrading after scoring only by an
amendment written before the affected numbers are seen.

## Power

From C6, the indirect baseline is 19/32 (Claude Code) and 17/32 (Codex). Exact two-sided McNemar, 32 pairs,
alpha .05, simulated with 3% of pairs going the other way (c), 20,000 draws:

| Cue condition rate | Power, baseline 19/32 | Power, baseline 17/32 |
|---|---|---|
| 1.00 (pointer recovers all of C6's direct effect) | 0.96 | 0.99 |
| 0.90 | 0.83 | 0.93 |
| 0.85 | 0.71 | 0.86 |
| 0.80 | 0.53 | 0.74 |

With c = 0, b >= 6 discordant pairs reach p < .05. 32 pairs per system is set by the fixture grid (4
environments x 4 paths x 2 sets); repeats of the same cell would not be independent. If the pointer
recovers less than about two thirds of the C6 gap, C7 is underpowered and NOT DETECTED must be read that
way. That limit is stated before collection.

## Cost, time and usage limits

- Cash: $0. Both CLIs run on the existing subscriptions, as in C5, C6 and Study A. Notional API-equivalent
  cost is logged per session and reported.
- Time: C6 ran 95 Claude Code attempts in 1 h 52 min at parallelism 6 and 90 Codex attempts in 1 h 48 min at
  parallelism 4. C7 runs 80 sessions per system at parallelism 4, concurrently: about 2-2.5 h wall clock
  expected, 4 h with one rate-limit pause per system. Hard deadline in the driver: 48 h after go.
- Usage limits: a rate-limit abort pauses that phase for 20 minutes (C4's PAUSE_S) and resumes at reduced
  parallelism; at most 8 pauses. Five consecutive infra or rate-limit aborts trip the circuit breaker: the
  phase stops and I report to ilya before resuming. Aborted sessions rerun from scratch at most once; the
  first non-aborted attempt is scored. If a phase cannot finish within the deadline, the unfinished pairs
  are reported as aborted (counted as not timely under ITT for the primary), and the verdict is computed
  only if the gate still passes.

## Resume path (tested before freeze)

The driver is a thin copy of `c6_drive.py`: append-only session ledger and assignment log per phase;
on restart it skips every key that has a non-aborted record and reruns aborted keys until the attempt cap.
Plan order is a pure function of the seed. Test, run before the freeze in dry mode (no model calls, fake
agent that edits files deterministically):
1. start a phase, kill the process after k sessions (k drawn at random, three trials);
2. restart with the same command;
3. assert: no key has two non-aborted records; every key completes; the plan order and the assignment of
   cue conditions are unchanged; the attempt cap is respected; a session killed mid-run is recorded as
   aborted and rerun from scratch.
The test log and its pass line are part of the freeze.

## Checks before session 1 (no model calls)

- c7_envs.py: for every environment, v1 and v2 reference implementations pass their own cases; the probe
  differs between v1 and v2; every v1 case set fails on v2 for the turn-1-6 function; the cue and no-cue
  prompts satisfy the assertions above; no forbidden words in the cue sentence or the commit subjects.
- Leak audit: no C7 environment name, function name, contract text or probe value appears in the public
  repo, the paper, the report or any earlier study (grep over the tree and git history).
- Dry run of all 160 sessions with the fake agent: scorer produces all three endpoints; the sham sessions
  score as unchanged.
- Pin check of both CLIs and models.

## Freeze

C7_FREEZE.json lists sha256 of this protocol, c7_envs.py, c7_drive.py, the imported C6/C5 modules, the
scorer, the resume test log and the plan for both phases. It is committed in local git before session 1.
The commit hash and freeze sha go to ilya; sessions start only after ilya's go.

## What C7 does not test

- Whether a pointer helps when the change is announced (C6 ind-notice is already at ceiling).
- Wordings other than the one cue sentence, cues on other turns, or cues in the system prompt.
- Other models or harnesses, or field incidence.
- Whether the effect generalises beyond these four fixture families; 32 pairs share four environments.
