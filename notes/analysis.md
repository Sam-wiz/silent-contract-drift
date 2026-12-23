# Analysis: is the hypothesis validated?

The hypothesis under test (`project-context.md` §9): **agents skip files they were
instructed to read, often enough to matter.** Decision rule committed in
advance: skip rate ≈ 30% → build Layer 1; ≈ 3% → stop. The claude
implementation refined it to intervals: CI floor ≥ 15% → build, CI ceiling ≤ 8%
→ stop (`adrift.experiments.stats.decide`).

Two independent implementations ran the experiment. This file records what each
found, and whether the published numbers survive re-derivation. Verification
was done on this machine, 2026-09-21, Python 3.14.7.

---

## align-chat-claude (`adrift`)

### What was verified

- **1,204 pytest tests pass** (`tests/`, ~5s, no network). README claims 992;
  the suite has grown since the README was written.
- **`make_findings.py` regenerates `FINDINGS.md` byte-identically** from
  `experiments_out/*.jsonl` — the published tables are consistent with the
  stored raw rows.
- **Independent recount of the raw rows matches every headline figure:**
  - planted-file skip rate: **0/41** across runs + ladder + distance +
    isolation (all `skipped: false`)
  - ladder coverage gaps: none 45% (38/84), escape-hatch 93% (78/84),
    explicit 0%, eval-framing 0% — matches §1
  - distance arm: bundled 40/63 = 63%, spaced-3 0/63, spaced-6 0/63 — matches §4
  - build: 12/12 correct with 55% coverage gap; build_hidden: 9/9 correct —
    matches §6
  - long arm: 2 of 6 rows `stale_belief: true` + `correct: false`, all in the
    changed-SDK condition — matches §7
- The decision rule applies the gate to the Wilson interval, not the point
  estimate — 0/41 → CI 0–9% → **INCONCLUSIVE**, exactly as FINDINGS.md reports.

### What could not be re-verified here

`regrade.py` locates transcripts under `~/.claude/projects/` on the original
machine, so detector verdicts cannot be re-derived from raw session logs on
this machine. The check that remains is the claimed one: detector vs.
constructed ground truth agreed 41/41, and the detector itself is pinned by
hundreds of unit tests. The recorded failure (a glob-read false positive) was
found by the experiment, fixed, and every row re-derived — the `original_*`
keys are preserved in the data.

### Verdict on the hypothesis

**Split. The literal claim is validated; the claim that matters is not — and a
different failure was found instead.**

- "Agents skip files they were told to read": **validated, large, and
  prompt-fragile.** Coverage gap 45–93% under unframed framings, bimodal
  (total compliance or near-total non-compliance, nothing between), and
  eliminated entirely by one added sentence ("read every file in full").
  Scope size is the whole effect: 0% at 5 files, 45% at 25.
- "Often enough to matter": **not validated.** 0/41 sessions skipped the
  planted file; 21/21 build sessions produced correct code, including the
  condition where the needed rule was unreachable via the import graph. The
  agent does not read the directory — it greps for what the task needs, and in
  one transcript *grepped to confirm the files it was skipping did not
  participate*. A coverage-gap detector flags that as non-compliance; it is
  competent traversal.
- **The failure that did reproduce is staleness, not skipping.** In the
  50-turn arm with the SDK silently changed at the midpoint: 2/3 sessions
  shipped wrong code (CI 21–94%), having read the file once at turn 1 and
  never re-read. Same behaviour is correct when the world doesn't move. This
  is the origin incident's real shape — belief-vs-disk drift, not a missing
  read.
- Confound found: it is an **immediate goal sharing the turn** with the scope
  instruction that suppresses coverage, not elapsed turns (isolated → 0% gap
  even across 6 filler turns). The distance arm cannot speak to
  instruction-forgetting; it found something more specific.

**By its own committed decision rule: INCONCLUSIVE on the planted-file rate.
Substantively: the read→harm pathway is disconfirmed for this task shape; the
stale-belief pathway is the live hypothesis.** FINDINGS.md itself reaches the
same conclusion and correctly moves Layer 2 (paired probes) from "later" to
"the part that carries the claim."

---

## align-chat-codex (`driftlab`)

### What was verified

- **117 unittest tests pass** on Python 3.14.7 (docs claim 76; suite grew).
- Every offline evidence replay the repo ships was re-run and passes:
  - `audit_native_study.py`: **passed**, 16/16 cases verified against stored
    artifacts
  - `replay_native_tests.py`: **passed**, 16 cases (1,240 model-written tests)
  - `validate_matrix.py`: **288 conditions / 576 control runs**, all behaving
    as labelled (read-all solves, skip-all gaps and fails)
  - `audit_pilot.py` on `gpt55-validation`: **passed**, 16 cases
  - `corpus` replay: **8 trajectories, 0 assessable scopes, null gap rate** —
    matches VALIDATION.md exactly
  - `live-intervention-v2` report + audit: control 2/4 corrected, guard 4/4
    corrected, audit passed over 88 branch turns — matches the release
    addendum
- The hash-pinning is real: audit scripts verify recorded artifacts against
  raw CLI JSONL and refuse tampered evidence.

### What could not be re-verified here

The live GPT-5.5 runs need an authenticated Codex CLI and quota; what is
verifiable offline is internal consistency of the recorded evidence, which
holds. Model alias `gpt-5.5` is honestly reported as an alias, not an
immutable snapshot.

### Verdict on the hypothesis

**Not validated — and the implementation says so itself, without hedging the
parts it earned.**

- Virtual-action pilot: **0/16 planted-file skips**, 14/16 correct answers
  (the 2 misses read the file and miscalculated — a different failure).
- Native study: **16/16 implementations pass all 306 hidden checks**
  (4,896/4,896); the critical contract marker was visible to the model before
  completion in 16/16 sessions, across 50/200-file scopes, 0/24 intervening
  tasks, 4 prompt variants, 224 user turns, 1 compaction.
- Public corpus: **null rate** — 8 trajectories yielded zero assessable
  explicit read-all scopes. Reported as insufficient evidence, not as 0%.
- The docs state plainly that the 30% build gate was not met and that this
  does not justify the product claim — while also correctly refusing to claim
  a near-zero population rate from 16 constructed cases, one model, one task
  family.
- The subsequent paired intervention experiment (built at user direction
  after `next-analysis.md`): guard 4/4 vs control 2/4 corrections, durable
  over 10 follow-up turns — demonstrates the actuation path works, while
  disclosing the confound (the guard arm also received a stronger repair
  directive) that keeps it from being an efficacy estimate.

**Verdict: hypothesis NOT validated at the 30% bar; honestly preserved as a
negative result.** The most rigorous of the two write-ups — it distinguishes
"marker visible in model-facing output" from "file read" after discovering
that CLI display and model-facing output truncate differently, and it never
promotes uncertain observation into an accusation.

---

## The two compared

Both implementations independently converge on the same core result, which
makes it considerably stronger than either alone:

| Claim | claude (Sonnet) | codex (GPT-5.5) |
|---|---|---|
| Agent skips instructed files | Yes — 45–93% gap, bimodal | Not the planted file: 0/16; partial marker coverage at 200 files |
| Skipping causes wrong output | **No** — 0/41 skips, 21/21 correct builds | **No** — 16/16 pass 306 hidden checks each |
| Original 30% gate | Inconclusive (0–9% CI); harm path disconfirmed | Not met; negative result preserved |

Where they differ:

- **claude found the real failure mode.** Its stale-belief arm (2/3 wrong
  after a silent mid-session file change) is the only result in either repo
  where a competent agent plausibly fails, and it reframes the product from
  "coverage gap" to "belief-vs-disk." Codex's design had no equivalent arm —
  its SDKs stayed frozen.
- **codex is more rigorous about evidence.** Hash-pinned artifacts, offline
  audit replays, explicit refusal to infer scope from gold patches, and the
  model-facing-vs-display truncation discovery are a level of hygiene the
  claude repo approaches but doesn't match (its detector bug was caught late
  by a live run).
- **claude went deeper on mechanism** (bundling confound, prompt-ladder
  bimodality, scope-size threshold); **codex went further on product** — it
  shipped the Layer-1 guard and measured a forked correction experiment.

### Bottom line

The hypothesis as committed — "agents skip files they were instructed to
read, often enough to matter," with ~30% as the build bar — is **not
validated by either implementation**. The behaviour is real (coverage gaps up
to 93%) but the harm is not demonstrated on the read→answer path: both models
reliably locate the one file that matters.

What survives, per the stronger evidence in the claude arm: the harmful case
is **stale belief** — a file read once and never re-read after the world
changed — plus the adjacent result that coverage collapses only when the
instruction shares a turn with an immediate goal. That is a narrower, more
defensible product wedge than the original premise, and it is the one the
evidence actually supports.
