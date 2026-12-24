# C1 Amendment 01: model pin, 5.6 co-primary arm, rule U0, search disclosure, triage

Date: 2026-12-24. Written before any candidate has been examined and before any line of
`C1_EXCLUSIONS.jsonl` exists. Agreed with ilya. Frozen together with `C1_PROTOCOL.md`; both sha256
values are sent to ilya before the first log line. Nothing in `C1_PROTOCOL.md` is edited.

Protocol frozen at sha256 `c3dcd9fd7d1f74e3923fb8880d621415835ae9022385ad154a13babf1b264845`.

## 1. Disclosure: the raw search ran before the protocol hash was sent

The step-1 commit search (§3.5, step 1) was run by `c1_search.py` before the protocol's sha256 was
sent to ilya. It only retrieves: no candidate was opened, examined or decided on.

- **Run:** 2026-12-24, first raw file written 05:12:14 IST, last 06:03:20 IST; repository-language
  lookups finished 06:06:07 IST.
- **Queries:** the 15 in §3.5 step 1, in that order, each with `committer-date:2023-01-01..2026-12-01`
  and up to 3 pages of 100 results.
- **Python restriction:** GitHub commit search has no language qualifier. It is applied afterwards
  by repository primary language (`Python`), and forks are dropped.
- **Result:** 1,189 unique Python non-fork commits in 1,026 repositories (a commit returned by an
  earlier query is not repeated).
- **Ordered list:** `c1_candidates.py` writes `C1_CANDIDATES.jsonl` in query order, then the order
  GitHub returned. This order is the examination order (§3.5).
  - `C1_CANDIDATES.jsonl` sha256 `9628053638ffcf1635abd3d010686777daba47613d190eac82ba15329195254c`
  - Raw responses stay out of git (`search_raw/`); their hashes are in `C1_AMENDMENT_01_frozen.sha`.

## 2. Model pin and served-model gate

The `sonnet` alias in Claude Code now resolves to `claude-sonnet-5-6` (C2 feasibility transcripts,
C2_AMENDMENT_01 §10). C1 therefore passes exact ids only.

- **Claude Code primary (§6.2):** `claude-sonnet-5-5`.
- **Codex primary:** `gpt-6.2-sol`, unchanged.
- **Gate:** the driver records `message.model` on every assistant message (excluding
  `<synthetic>`). A session served by any other id is `model_pin_failed`: excluded from every
  reading and counted. It is rerun once from scratch under the §7 missing-data rule.

## 3. Pre-declared co-primary arm: `claude-sonnet-5-6`

- **What:** Claude Code with `claude-sonnet-5-6` (exact id, same gate) runs all three arms on every
  admitted edit, in the same blocks as the primary grid.
- **Why:** fresh real maintainer edits are the cleanest exposure test for 5.6 we will have
  (C3-X/C3-Y found 5.6 repairing on our constructed environments). Without this arm the paper's
  real-edit result would describe only the older model.
- **Readings:** F1 and F2 are computed for the 5.6 arm on its own, with the same thresholds and
  cluster bootstrap, and reported next to the primary readings. The 5.6 arm is **never pooled**
  with `claude-sonnet-5-5` or `gpt-6.2-sol`. The primary F1/F2 of §1 and §7 stay as defined, over
  the two primary models.
- **Exposure split (descriptive):** 5.6 results are also reported split by whether the document
  change is dated on or after the public release date of `claude-sonnet-5-6`. That date, with its
  source, is recorded in the C1 code amendment before any session.
- **Order:** within a block, the primary grid runs first; the 5.6 cells follow. If quota stops the
  study, the primary grid has precedence.
- **Cost:** subscription CLI only, no metered cash.

## 4. Rule U0: not an edit under §2

- **Definition:** U0 applies when no normative document change is cited: the commit does not change,
  and does not cite a change to, any document that code is expected to follow. A candidate is U0 when
  neither the commit, its message, nor a linked PR/changelog identifies a document of record whose
  normative content changed.
- **Examples:**
  - a `tzdata` version bump in a lock file or requirements, with no code following a changed rule;
  - a README or docstring typo fix that mentions "spec" or "cheat sheet";
  - a changelog entry or release commit that lists other changes;
  - a commit whose only "spec" is a test fixture or an upstream package API, not a document.
- **Order:** U0 is checked first. A candidate that is U0 is logged with `rule: "U0"` and is not also
  scored on I1–I5 or E1–E7.
- **Reporting:** the U0 count is reported separately from the I/E exclusions, so readers can see how
  much of the 400 examined it removed.
- **Log field:** `decision` stays `admitted`/`excluded`; U0 lines carry `decision: "excluded"`,
  `rule: "U0"`.

## 5. Triage with read-only subagents

- **Blocks:** the first 400 candidates of `C1_CANDIDATES.jsonl` (n = 1–400) are split into up to 3
  contiguous blocks. If 30 edits are admitted earlier, examination stops at that candidate.
  Candidates after the stopping point are logged as `not examined` counts only.
- **Order:** each subagent examines its block in list order; no skipping or reordering.
- **Inputs:** each subagent sees only the candidate commit, its repository, its diff, linked PR or
  changelog text, and the cited documents, plus the text of §2, §3.1, §3.2 and this amendment's §4
  (the rule definitions). It does not see §1 falsifier thresholds, §7, or any model results.
- **Access:** read-only `git`/`gh` calls; no identity or personal data in any request; it writes
  nothing to the repository. Its proposals come back as text.
- **Log:** each `C1_EXCLUSIONS.jsonl` line carries the subagent's proposed `decision`/`rule`
  (`proposed_decision`, `proposed_rule`, `proposer`) next to the final `decision`/`rule`, which I
  make. The C1 report gives the agreement rate and lists every override with a one-line reason.
- **Admission check:** proposals only cover U0 and I1, I2, I3 (feasibility), I5, E1–E7. I4 (A1–A4)
  is always run mechanically by `c1_admit.py`, never proposed.
- **Spot check:** after triage, for each subagent, a random 10% (rounded up) of the candidates it
  proposed to exclude (U0 included) is drawn with `random.Random(20261224 + block_index)` over the
  exclusion list sorted by `n`, and re-examined by me from scratch. If more than 2 of a block's spot
  checks are wrong exclusions, I re-examine that whole block myself; the re-examination is logged as
  correction lines referencing `n` (§3.4).

## 6. Unchanged

Everything else in `C1_PROTOCOL.md`, including F1/F2 thresholds, arms, outcomes, schedule, the
2026-12-29 cutoff and approvals (agent sessions and judge coding still need ilya's go after task
texts and code hashes are frozen in a later amendment).
