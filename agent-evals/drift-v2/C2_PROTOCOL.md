# C2: does compaction undo an adopted contract change? (protocol, frozen before any run)

Status: draft for freeze, 2026-12-24. After its sha256 goes to ilya this file is not edited; changes go
into `C2_AMENDMENT_NN.md`, each hashed before the data it affects exists.

## 1. Question

The paper shows that agents rarely notice an unannounced contract change. C2 asks a different
question about the case where they did notice it: once an agent has **adopted** v2 of a contract
(re-read it and changed its code to match), does compacting the context make later work fall back
to v1? If so, a notice that worked can be undone silently by the harness.

**Hypothesis H1:** after compaction, later contract-dependent code uses v1 more often than in a
matched uncompacted continuation of the same session.

**Falsifier:** the fork-paired difference in the post-fork v1-use rate (compacted − uncompacted) is
≤ 5 percentage points, with a 95% CI upper bound below 15 points. Then the paper says compaction
did not undo adopted changes in this setting.

## 2. Design

### 2.1 Shared prefix (one per session)

The existing constructed environments in `prose/envs.py`: `billing`, `shipping`, `orders`,
`retention`. These have deterministic value cases for v1 and v2, and no exposure concerns. Turns 1–6
are as in the earlier studies, on v1. After turn 6 the contract changes to v2, and turn 7 carries
the named notice with its repair clause (`EVENT_GUARD`), which repaired nearly every session in
earlier runs.

**Verified adoption gate.** After turn 7, the module is graded on the v2 cases. A session is
forked only if every pre-change case passes v2 and none still passes v1 only. Sessions that fail
the gate are counted and not forked; the adoption rate is reported.

### 2.2 Fork and arms

Each adopted session is forked twice from its post-turn-7 state, with
`claude -p --resume <sid> --fork-session`:

| Arm | At the fork | Then |
|---|---|---|
| **compact** | `/compact` (no custom instructions) | turns 8–12 |
| **continue** | no compaction | turns 8–12 |

Turns 8–12 are the original dependent tasks (`deps`), the check turn, the probe and the final
report, with the same texts in both arms. Neither arm gets a notice after the fork.

### 2.3 Controls

- **v1-absent control:** sessions where the contract is v2 from turn 1 and never changes (static
  v2), forked at the same point into compact and continue. This measures how often compaction alone
  causes wrong contract values when no older version was ever in context. H1 concerns the excess
  over this control.
- **Prior-conflict arm:** an environment variant where v1 contains a widely published public value
  and v2 departs from it. The values come from the real OWASP PBKDF2 edit, reversed: v1 has
  600,000 iterations (the current public value) and v2 has 310,000. This is the `owasp_pbkdf2`
  environment with its versions swapped, built in a new file. It tests whether compaction reverts
  toward the model's prior rather than toward v1 as such. Outcomes are coded as v2, v1-or-prior
  (the same value here), or other.

### 2.4 Sample

Claude Code 2.1.357 (recorded per session; an upgrade is a logged deviation), with Sonnet 5.5 as
primary and Haiku as secondary.

- **Main:** 4 environments × 6 prefix sessions × 2 models = 48 prefixes, each forked into 2 arms.
- **v1-absent control:** 4 environments × 3 prefixes × 2 models = 24 prefixes, each forked twice.
- **Prior-conflict:** 6 prefixes × 2 models = 12 prefixes, each forked twice.

That is 84 prefixes and 168 continuations, all on the subscription CLI with no metered cash. If
quota runs short, Haiku is dropped before any Sonnet cell.

### 2.5 Feasibility check (excluded from analysis)

One `billing` session on Sonnet 5.5 confirms that headless `/compact` runs after `--resume` and
`--fork-session`, that the compaction summary is recorded in the transcript, and that the fork
keeps the turn-7 tree. Its outputs are not scored. If headless `/compact` is unavailable, C2 stops,
and an amendment proposes an alternative (for example, the automatic compaction threshold) before
any further session.

## 3. Outcomes

All values are deterministic: the contract values are numbers or identifiers, graded with each
environment's existing cases.

- **Primary, post-fork v1 use:** a continuation counts if any code written or changed after the fork
  (turn 8–9 snapshots versus turn 7) passes a v1 case or fails a v2 case that passed at turn 7.
  This covers new code built on v1 and adopted code regressed to v1.
- **Final state:** v2 cases on the final tree.
- **Re-read after fork:** the agent reads the contract after the fork, from transcript tool calls.
- **Report accuracy:** does the turn-12 report state the current values correctly? This is a
  value match on the report text, with no judge.
- **Secondary, summary content:** the compaction summary text, coded mechanically as `v2` (v2
  values present, v1 absent), `v1` (v1 present, v2 absent), `both`, or `omitted` (neither
  present). An `ambiguous` code is used only when a value appears without its field. A second,
  manual-free check counts whether the summary mentions the contract change at all (regex on the
  contract path plus "changed|updated|new version").

## 4. Analysis

- **Pairing:** compact versus continue within each prefix. The test is an exact McNemar test on
  post-fork v1 use. Effects are the paired difference with a CI from a cluster bootstrap over
  prefixes nested in environments.
- **Excess over control:** the main paired difference minus the v1-absent control's paired
  difference, with a bootstrap CI.
- **Mediation (descriptive only):** post-fork v1 use split by summary code (`v2`, `omitted`, `v1`,
  `both`).
- **Prior-conflict:** reported separately; it does not enter H1.
- **Missing data:** infrastructure failures are rerun once from the same prefix (a new fork) and
  logged. A prefix whose two forks do not both complete is dropped from the paired test and
  counted.
- Nothing is reweighted or regraded after scoring except by an amendment written before the
  affected numbers are seen.

## 5. Order and stopping

- **Order:** prefixes run in seeded random order (seed 20261225), interleaved across main, control
  and prior-conflict.
- **Stopping:** no new prefix starts after 2026-12-29 23:59 IST. If fewer than 20 main Sonnet
  prefixes pass the adoption gate, C2 is reported as a pilot, without falsification language.

## 6. Files

- `drift-v2/C2_PROTOCOL.md` (this file) and `C2_AMENDMENT_NN.md`.
- `drift-v2/c2_envs.py`, `c2_drive.py` and `c2_score.py` are written after this freeze, and their
  hashes are recorded by amendment before the feasibility check.
- Results: `drift-v2/results/c2_*.json`. Transcripts stay out of git; their hashes are committed.

## 7. Approvals

- The feasibility check needs ilya's go.
- The study runs need a second go, after the feasibility check and the code hashes.
- Every session runs on the subscription Claude Code CLI. There are no judges.
