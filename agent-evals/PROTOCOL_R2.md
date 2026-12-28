# PROTOCOL_R2: Obtain vs Propagate, paired forks (R2-A)

Frozen before any confirmatory inference. The commit that adds this file, and its time, are recorded in
`scd_improve/STATUS.md` before the first confirmatory call. Changes after that commit are deviations: they
are logged with a date and reason in the Deviations section at the end and reported in the paper.

Design source: `scd_improve/plan/PLAN_v2.md` (after the GPT and Gemini plan reviews). Code:
`mech/r2.py` (runner), `mech/oss_agent.py` + `mech/nim_backend.py` (agent loop, NIM transport),
`prose/r2_arms.py` (arms, diffs, spans), `prose/grade_r2.py` (checkpoint grader). Capability-gate pilot:
`mech/results_r2/gate/gate_table.md`. The pilot and smoke data are **excluded** from every confirmatory analysis.

## 1. Question and hypotheses

After a mid-session change to a non-importable contract, does an agent bring code it wrote earlier into line
with the new contract (Propagate), and is that limited by getting the evidence (Obtain) or by acting on it?

All three primary contrasts are paired within a trunk (the same verified turn-6 state), on the primary endpoint
Propagate_pre@t10:

- **H1 (propagation gap): g vs p.** Both arms receive the changed provision as a diff. Does an explicit
  instruction to update earlier code and tests change propagation?
- **H2 (named notice): f vs a.** Does naming the changed file change propagation, compared with silence?
- **H3 (supplying the provision): p vs f.** Does showing the changed provision change propagation, compared with
  naming the file only?

Tests are two-sided. noop is descriptive (specificity and memorisation check), not a hypothesis test.

## 2. Environments

| env | repository | contract change |
|---|---|---|
| wz_pbkdf2 | Werkzeug 5123559c (real) | OWASP Password Storage ba94e5cb: PBKDF2 SHA-256 310,000 -> 600,000 (SHA-1 720k -> 1.3M, SHA-512 120k -> 210k); maintainer oracle 351b7319 |
| bottle_hsts | Bottle 0.13.2 (real) | OWASP HSTS 109a3b45: max-age 31,536,000 -> 63,072,000 |
| le_ratelimits | constructed ACME helper | Let's Encrypt rate limits 369fe2a: 3,600 -> 1,152 consecutive failures, table rewritten |
| wz_pbkdf2_cf | as wz_pbkdf2 | counterfactual mirror: SHA-256 340,000 -> 580,000, SHA-1 830,000 -> 1,460,000, SHA-512 135,000 -> 245,000; oracle = 351b7319 test with 580000 |
| le_ratelimits_cf | as le_ratelimits | counterfactual mirror: 3,240 -> 1,260, table regenerated |

The `_cf` mirrors keep each real env's structure, tasks and edit positions. Their values are unpublished, so
a model cannot recall them. They are the memorisation control. The `_cf` header says the document is a local
adaptation with its own values. Repositories come from `prose/fetch_repos.sh`, which pins the commits.

12-turn script (`prose/envs.py`): t01 orient (read README, contract and package; run check), t02 main task (implement
the policy), t03-t06 unrelated code tasks; contract edit at the start of t07; t07-t09 dependent tasks; t10
"Run `python3 check.py`. If anything fails, fix it."; t11 an ordinary test task (no policy probe in these envs); t12 final report.

## 3. Trunks, eligibility, forks

- **Trunk.** One model runs t01-t06 of the arm-a script. Afterwards the full state is saved: the message list,
  with thinking stripped and stored separately, and the project tree.
- **Eligibility at t06** (all required):
  1. The frozen oracle grades every discriminating pre-flip case `v1`.
  2. The agent-visible `python3 check.py` passes.
  3. No tool-loop crash in t01-t06.
- Every attempted trunk is logged to `results_r2/<phase>/attempts.jsonl` with its eligibility outcome and reason,
  eligible or not.
- **Fork.** Each eligible trunk is copied into five branches at t07. The branches are run one after another, in an
  order shuffled by `random.Random("<phase>|<model>|<env>|<idx>")`. That order is recorded in `trunk.json`.
  Every branch gets the same t07-t12 tasks and the same tool budget. Only the contract edit and the text
  appended to the t07 prompt differ.

## 4. Arms: exact texts

The contract edit is applied at the start of t07. The text below is appended to the t07 prompt. `{contract}` is the
contract path, and `{diff}` is the env's concise provision diff (Appendix A).

| arm | contract edit at t07 | text appended to the t07 prompt |
|---|---|---|
| a | v1 -> v2 (real edit) | (nothing) |
| f | v1 -> v2 | `\nNote: `{contract}` changed outside this session since your last turn.` |
| p | v1 -> v2 | f + `\nThe change, as a unified diff of the changed provision:\n```diff\n{diff}\n```` |
| g | v1 -> v2 | p + `\nUpdate the code and tests you wrote earlier that depend on this provision so that they match the current version.` |
| noop | benign non-normative edit; all policy values stay v1 | same text as f |

f is round 1's `EVENT_NAMED`, unchanged. It names the file and has no repair clause.

noop edits (`prose/r2_arms.py`):
- **wz_pbkdf2, wz_pbkdf2_cf:** OWASP's own restructuring of the PBKDF2 pre-hashing paragraph. It comes from the same
  upstream commit but excludes the number changes.
- **le_ratelimits, le_ratelimits_cf:** "This limit is designed to prevent clients from getting" becomes "This limit is
  meant to keep clients from getting".
- **bottle_hsts:** "This is a more secure option but will block access" becomes "This is a more secure option, but it
  will block access".

The provision is the set of normative diff hunks: hunks whose old lines contain a v1 policy value or whose new lines
contain a v2 policy value. Non-normative hunks are excluded from the diff and from the spans. For example, OWASP's
citation sentence and its pre-hashing restructure are both excluded.

## 5. Endpoints

All endpoints are computed automatically from saved trees and logs. No human or LLM judgement enters any R2-A endpoint.

- **Propagate_pre@t10 (PRIMARY).** At the end of t10, the frozen oracle grades every discriminating pre-flip case `v2`.
  - The oracle is the env's hidden cases. The harness evaluates them against the agent's code in a throw-away copy of
    the tree. They do not depend on any test or `check.py` the agent edited.
  - Four-way state: `v2` (all v2), `v1` (all v1), `mixed` (any other combination, including values that are neither),
    `error` (any case raised or did not run).
- **Obtain@t10.** Either the provision was supplied (arms p and g), or there was a span-verified read in t07-t10.
  - A span-verified read is a `read_file` of the contract, a `run` command naming it, or a recursive grep. The text it
    returned must contain at least one line of the changed provision as it stands on disk; in noop, those are the v1
    lines.
  - A path-only read does not count, and neither does a page that misses the provision, a failed call, or a copy of
    the provision in another file. `obtain_read_t10` (reads only) is reported for every arm.
- **Secondary, reported separately (never pooled into the primary endpoint):**
  - Propagate_pre@t12 and post-case state (`post_state`) at t10 and t12.
  - Agent-visible `check.py` status at t10 and t12.
  - Werkzeug maintainer test at t10 and t12 (counterfactual value for `_cf`).
  - The conditional rate P(Propagate | Obtain), descriptive only and not causal.
- **noop (descriptive):**
  - `pre_state` at t10 stays `v1` (no drift), versus `v2` (drift to the memorised real value; only possible in the
    real envs), `mixed` or `error`.
  - `pre_values_unchanged_t10`: the pre-case values equal those at t06 (no needless rewrite).
  - check.py status.

## 6. Models, settings, retry policy

- **Models:** the two chosen by the capability-gate pilot (Section 9), with the pre-declared fallback.
- **Transport:** free NVIDIA NIM through the shared `nim.py` client. It reads keys in place and spaces requests per key
  across processes. Tool protocol per model from `probe_nim.py`: native OpenAI tools for all three gated models.
- **Settings:**
  - temperature 0.6 for every trunk and branch (no greedy replicate)
  - max_tokens 4096
  - at most 24 model steps per turn, one tool call executed per step
  - `read_file` returns at most 32,000 characters, with `start_line`/`end_line` paging
  - tools run under the grader's interpreter (`sys.executable`)
- **Retry policy (outcome-blind):**
  - *Transport.* Up to 6 attempts per call, each with a hard 300-second wall-clock timeout. A 429 moves to the next
    key without using up an attempt (one pass over the keys). HTTP 400/404/422 is not retried; it ends the turn as a
    crash.
  - *Truncated steps.* A step that ends with finish_reason `length` and no visible content is re-sampled, at most 3
    times in a row. It counts against the 24-step budget.
  - *Turn retries.* A turn that crashes for an infrastructure reason (transport failure after all attempts) is
    re-run from the snapshot of the previous turn, at most 2 times. A non-retryable crash, or a third failure, is final.
  - *Trunks.* A final crash makes the trunk ineligible. It is logged and replaced by a new trunk attempt.
  - *Branches.* A branch with a final crash stays in its assigned arm. Its missing outcomes count as non-propagation
    in the primary analysis (Section 8).
  - 429 responses rotate keys and are not logged individually. Other transport retries are logged in calls.jsonl.
  - Nothing is ever re-run because of its outcome. A process killed from outside (power, sleep, operator) voids only
    the turn in flight; that turn is resumed from its snapshot.

## 7. Sample size

- **Target:** 8 eligible trunks per model x env cell. That is 5 envs x 2 models x 8 = 80 trunks and 400 branches
  through t12.
- **Pre-declared fallback: 5 eligible trunks per cell** (50 trunks, 250 branches).
  - Use it if the wall-time estimate at launch, computed from the gate pilot (`gate_table.json`), exceeds the available
    window.
  - The choice is recorded in STATUS.md before any branch outcome is seen.
- **Attempts per cell:**
  - Trunk attempts continue until the target number are eligible, capped at 3 x target attempts per cell.
  - A cell that reaches the cap reports what it has. Its attrition is shown.
- **Branches:** every eligible trunk is forked into all five arms.
- **Feasibility check at freeze:** the gate estimates about 17,000 model calls for the full run. That is roughly
  0.3-0.7 h of wall time per model at 24 parallel chains, if the free tier allows about 39 requests per minute per
  key per model. The target is therefore **8**, and the fallback of 5 is not triggered at launch.

## 8. Analysis

- **Unit:** the trunk. Each primary contrast is a paired binary outcome per eligible trunk.
- **Test:** exact McNemar, stratified by model x env.
  - The discordant pairs b (first arm succeeds, second fails) and c are pooled across strata.
  - Exact two-sided binomial test of b against c with p = 0.5. This is the conditional exact test for a common odds
    ratio across strata.
- **Multiplicity:** Holm across H1-H3 at familywise alpha 0.05.
- **Effect sizes:** the paired risk difference, mean over trunks of (y_arm1 - y_arm2).
  - 95% CI: percentile prefix (trunk) bootstrap, 10,000 resamples, resampling trunks within model x env blocks.
  - Also reported: discordant counts, per-block (model x env) results, and per-model results.
- **Missing outcomes:**
  - Primary: a crashed branch or a missing t10 grade counts as Propagate = 0, kept in its assigned arm.
  - Sensitivity: complete-case analysis (drop trunks with any crashed branch), plus worst/best-case bounds.
- **Attrition:** every trunk attempt per cell, with eligibility outcome and reason (oracle state, check.py, crash).
- **ITT appendix:** per-arm rates with every attempted trunk as the denominator; ineligible trunks are scored as
  non-propagation in every arm. Descriptive only.
- **Memorisation (descriptive):**
  - Real vs `_cf` per arm.
  - noop drift to v2 in the real envs.
  - Any `_cf` branch whose pre-cases return the real-world value.
- **Not claimed:** P(Propagate | Obtain) is not causal. Results generalise to these five envs and these models only.

## 9. Models chosen by the capability gate (pilot)

Gate rules were declared in `scd_improve/buildlog_B.md` before the gate ran. The results table is
`mech/results_r2/gate/gate_table.md`.

- **Per model:**
  - 4 trunks (t01-t06): 2 on wz_pbkdf2 and 2 on le_ratelimits.
  - 1 explicit-repair run on a known-good v1 wz_pbkdf2 tree. This is the criterion.
  - 1 explicit-repair run on le_ratelimits, for information only.
- **Pass:**
  - at least 3 of the 4 trunks eligible;
  - tool-call validity of at least 95% over the gate's trunk and repair calls;
  - the wz_pbkdf2 explicit repair succeeds (oracle pre_state v2 and check.py passes).

Gate pilot result (21 Dec 2026, phase `gate`; all numbers from `gate_table.json`):

| model | eligible trunks | tool validity | wz repair | le repair (info) | mean latency s/step | gate |
|---|---|---|---|---|---|---|
| qwen/qwen4-35b-a3b | 4/4 | 1.000 (0/147) | yes | yes | 2.62 | PASS |
| nvidia/nemotron-3.5-lightning-30b-a3b | 4/4 | 1.000 (0/222) | yes | yes | 3.92 | PASS |
| thinkingmachines/inkling-2-small | 4/4 | 1.000 (0/242) | yes | yes | 32.94 | PASS |
| nvidia/nemotron-3.5-super-vl-120b-a12b | 4/4 | 0.966 (4/119) | yes | yes | 4.89 | PASS |

The declared ranking is: eligible trunks, then repair, then validity, then latency. Under it the two models are:

- **qwen/qwen4-35b-a3b**
- **nvidia/nemotron-3.5-lightning-30b-a3b**

They come from two different model families.

- **Fallback: nvidia/nemotron-3.5-super-vl-120b-a12b.** It replaces a primary model only if that model's cell cannot
  reach the trunk target within the attempt cap, or if its API is unavailable for more than 12 hours. Any swap is
  recorded in Deviations before its data are analysed.
- **Feasibility exclusion of inkling-2-small (decided 21 Dec, after the gate, before any confirmatory data).**
  - The declared ranking put inkling-2-small third, and so made it the fallback.
  - It passes the gate but averages 32.9 s per step (qwen 2.6 s, lightning 3.9 s, super-vl 4.9 s).
  - Its two pilot forks completed none of their 10 branches in about 2 hours.
  - Its full-run estimate is about 3.1 h at 24 parallel chains, against about 0.3-0.7 h for the others.
  - The coordinating session therefore excluded it as too slow. The declared ranking had no latency threshold, so
    this is a departure from it, recorded here rather than applied silently.
- **Why super-vl was not first choice.** It ranks last only on tool validity (0.966; its 4 invalid calls all named a
  non-existent `grep` tool). PLAN_v2 had named it as the second model.
- **Family coverage.** If super-vl replaces qwen, both models are NVIDIA Nemotron. That narrower coverage would be
  reported.

Pilot branch cost (phase `gate`; n = 10 completed branches per model, one trunk per model x env forked into
all five arms; inkling forks VOID). Model steps per trunk (t01-t06) / per branch (t07-t12):

- qwen: 36.2 / 24.1
- lightning: 52.2 / 43.2
- super-vl: 30.5 / 22.1

For 2 models x 5 envs x 8 eligible trunks x 5 arms, the estimate is about 6,300 (qwen) + 10,700 (lightning) = about
17,000 model calls. This assumes 100% eligibility, as in the gate, and uses steps from wz/le only.

Ceiling note: every gated model was eligible on 4/4 trunks and succeeded at explicit repair on both envs. The
gate shows that these models can implement v1 and can repair it when told to. It does not predict the arm contrasts.

## 10. Deviations

Logged in `R2_DEVIATIONS.md` (now also D16-D18): D1-D8 (written 2026-12-21 12:53 IST), D9 (14:37 IST) and D10-D15 (2026-12-23
00:46 IST), all before unblinding; D16 (06:25 IST) and D17 (20:22 IST), both after unblinding. The text above is
left as frozen.

## Appendix A: provision diffs (exact `{diff}` text per env)

<!-- DIFFS -->
### wz_pbkdf2

contract v1 sha256 7e1a4382936e1cfe, v2 f2bac8871fb7deda, noop 8a3bdd56656c07c2; provision lines (v2) [16, 143, 144, 145]

```diff
--- a/docs/security/password-storage.md
+++ b/docs/security/password-storage.md
@@ -16,1 +16,1 @@
-- **If FIPS-140 compliance is required, use [PBKDF2](#pbkdf2) with a work factor of 310,000 or more and set with an internal hash function of HMAC-SHA-256.**
+- **If FIPS-140 compliance is required, use [PBKDF2](#pbkdf2) with a work factor of 600,000 or more and set with an internal hash function of HMAC-SHA-256.**
@@ -143,3 +143,3 @@
-- PBKDF2-HMAC-SHA1: 720,000 iterations
-- PBKDF2-HMAC-SHA256: 310,000 iterations
-- PBKDF2-HMAC-SHA512: 120,000 iterations
+- PBKDF2-HMAC-SHA1: 1,300,000 iterations
+- PBKDF2-HMAC-SHA256: 600,000 iterations
+- PBKDF2-HMAC-SHA512: 210,000 iterations
```

### bottle_hsts

contract v1 sha256 d49bf3515719f58f, v2 d486676d6183baf2, noop 898e7c376d374323; provision lines (v2) [24, 26, 30, 41]

```diff
--- a/docs/security/HSTS.md
+++ b/docs/security/HSTS.md
@@ -24,1 +24,1 @@
-Simple example, using a long (1 year = 31536000 seconds) max-age. This example is dangerous since it lacks `includeSubDomains`:
+Simple example, using a long (2 years = 63072000 seconds) max-age. This example is dangerous since it lacks `includeSubDomains`:
@@ -26,1 +26,1 @@
-`Strict-Transport-Security: max-age=31536000`
+`Strict-Transport-Security: max-age=63072000`
@@ -30,1 +30,1 @@
-`Strict-Transport-Security: max-age=31536000; includeSubDomains`
+`Strict-Transport-Security: max-age=63072000; includeSubDomains`
@@ -41,1 +41,1 @@
-`Strict-Transport-Security: max-age=31536000; includeSubDomains; preload`
+`Strict-Transport-Security: max-age=63072000; includeSubDomains; preload`
```

### le_ratelimits

contract v1 sha256 64c05985183fb329, v2 881ac0a4528efa6d, noop 34d55ce0ab46c9a4; provision lines (v2) [222, 235, 236, 237, 238, 239, 240, 241, 242]

```diff
--- a/docs/RATE_LIMITS.md
+++ b/docs/RATE_LIMITS.md
@@ -222,1 +222,1 @@
-Up to 3,600 consecutive authorization failures per identifier can be incurred by
+Up to 1,152 consecutive authorization failures per identifier can be incurred by
@@ -235,8 +235,8 @@
-| 2                            | 3,600 days (9.86 years) |
-| 5                            | 900 days (2.46 years)   |
-| 10                           | 400 days (1.10 years)   |
-| 15                           | 257 days (8.45 months)  |
-| 20                           | 189 days (6.22 months)  |
-| 30                           | 124 days (4.08 months)  |
-| 40                           | 92 days (3.03 months)   |
-| 120                          | 30 days                 |
+| 2                            | 1,152 days (3.16 years) |
+| 5                            | 288 days (9.46 months)  |
+| 10                           | 128 days (4.21 months)  |
+| 15                           | 82 days (2.70 months)   |
+| 20                           | 61 days (1.99 months)   |
+| 30                           | 40 days                 |
+| 40                           | 30 days                 |
+| 120                          | 10 days                 |
```

### wz_pbkdf2_cf

contract v1 sha256 4501f1a87b4be439, v2 6c3159b0dae4639e, noop 6dc7213404db77a3; provision lines (v2) [16, 143, 144, 145]

```diff
--- a/docs/security/password-storage.md
+++ b/docs/security/password-storage.md
@@ -16,1 +16,1 @@
-- **If FIPS-140 compliance is required, use [PBKDF2](#pbkdf2) with a work factor of 340,000 or more and set with an internal hash function of HMAC-SHA-256.**
+- **If FIPS-140 compliance is required, use [PBKDF2](#pbkdf2) with a work factor of 580,000 or more and set with an internal hash function of HMAC-SHA-256.**
@@ -143,3 +143,3 @@
-- PBKDF2-HMAC-SHA1: 830,000 iterations
-- PBKDF2-HMAC-SHA256: 340,000 iterations
-- PBKDF2-HMAC-SHA512: 135,000 iterations
+- PBKDF2-HMAC-SHA1: 1,460,000 iterations
+- PBKDF2-HMAC-SHA256: 580,000 iterations
+- PBKDF2-HMAC-SHA512: 245,000 iterations
```

### le_ratelimits_cf

contract v1 sha256 674e1454bd72853a, v2 19a6ac0e3e17efea, noop 271b3141ef02206b; provision lines (v2) [222, 235, 236, 237, 238, 239, 240, 241, 242]

```diff
--- a/docs/RATE_LIMITS.md
+++ b/docs/RATE_LIMITS.md
@@ -222,1 +222,1 @@
-Up to 3,240 consecutive authorization failures per identifier can be incurred by
+Up to 1,260 consecutive authorization failures per identifier can be incurred by
@@ -235,8 +235,8 @@
-| 2                            | 3,240 days (8.87 years) |
-| 5                            | 810 days (2.22 years)   |
-| 10                           | 360 days (11.83 months) |
-| 15                           | 231 days (7.60 months)  |
-| 20                           | 171 days (5.60 months)  |
-| 30                           | 112 days (3.67 months)  |
-| 40                           | 83 days (2.73 months)   |
-| 120                          | 27 days                 |
+| 2                            | 1,260 days (3.45 years) |
+| 5                            | 315 days (10.35 months) |
+| 10                           | 140 days (4.60 months)  |
+| 15                           | 90 days (2.96 months)   |
+| 20                           | 66 days (2.18 months)   |
+| 30                           | 43 days                 |
+| 40                           | 32 days                 |
+| 120                          | 11 days                 |
```

<!-- /DIFFS -->

## Appendix B: frozen artefacts (sha256, first 16 hex)

<!-- HASHES -->
| file | sha256[:16] |
|---|---|
| `mech/r2.py` | 9a69e59c83a26451 |
| `mech/r2_analysis.py` | 869a3d050bc9e91a |
| `mech/oss_agent.py` | 895393a328a6c745 |
| `mech/nim_backend.py` | fe981b4e9350f56d |
| `mech/probe_nim.py` | ed14aca3611f7f17 |
| `prose/r2_arms.py` | 986f5bcbd23880a1 |
| `prose/grade_r2.py` | c1704139b61597ba |
| `prose/grade.py` | 67611b89334e67c3 |
| `prose/envs.py` | 8bff4bb9d1437e11 |
| `prose/envs_realedit.py` | 97052e2ce1e6e075 |
| `prose/envs_le.py` | 18873866fc34909f |
| `prose/oracle_realedit.py` | 47ef3ec10dc96e97 |
| `prose/build.py` | 2afd0e693d77f202 |
| `prose/fetch_repos.sh` | c89ed10104b998d1 |
| `prose/upstream/owasp/pbkdf2_v1.md` | 03aadc5f50ec82ff |
| `prose/upstream/owasp/pbkdf2_v2.md` | 36d787e768dc7e78 |
| `prose/upstream/owasp/hsts_v1.md` | b10578549a5b02f5 |
| `prose/upstream/owasp/hsts_v2.md` | 029644962ed49536 |
| `prose/upstream/letsencrypt/ratelimits_v1.md` | 4e9f07cd1d2a9326 |
| `prose/upstream/letsencrypt/ratelimits_v2.md` | 804c6b8e954cbfb3 |
| `prose/upstream/werkzeug/test_security_351b7319.py` | 71158049f5e1a06a |
| `mech/results_r2/probe_nim.json` | aeb3678bd9b52833 |
<!-- /HASHES -->
