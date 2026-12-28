# Exp D: pointer heads in free generation (Qwen3-8B, NDIF). Pre-registration

**Status: FROZEN (see `expd_freeze.json`).** Written 2026-12-21. The draft (`PROTOCOL_EXPD_DRAFT.md`) has been revised
to apply GPT's review (`review_gpt.md`); §13 maps each review point to its change. Freezing is part of the run step:
`python expd.py freeze` writes SHA-256 hashes of this file, `expd.py`, `expd_mock.py`, `expd_analysis.py`,
`expd_heads.json`, `expd_controls_matched.json` and `expd_manifest.json` to `expd_freeze.json` and `STATUS.md`. The runner
will not start `calib`, `clean` or `patch` on NDIF unless the freeze exists and every hash still matches. Any later change
goes in a dated amendment (§14), written before the results it affects are seen, and needs a new freeze.

**Run settings, confirmed by Pranav on 2026-12-21 (recorded before the freeze):**
- significance level **α = 0.05** (Holm over rand0–4), used together with the count rule of §8;
- the **primary panel of 12 histories** (core, §3) is the only basis of the decision label;
- the **layer-matched random sets** (`expd_controls_matched.json`, match0–4) are a **secondary** comparison with their own
  Holm family and no success threshold;
- the **28 extra retention histories** (extended S/R, §3 and §6) are optional and descriptive. They run only after the
  primary panel has finished and been reported, and only if NDIF is quiet;
- **queue rule (operational, not an analysis choice):** before starting and before each phase (calib, clean, patch,
  extended), the NDIF queue is checked with `ndif_queue_probe.py`. NDIF's `/status` exposes no job count, so the signal
  is the queue position NDIF reports for one tiny Qwen3-8B probe job; no study job is submitted while that position is
  above 3 (re-check every 5 min). Checks are logged to `results/logs/queue_checks.log`.

**Work done before the freeze (all disclosed here):**
- The feasibility smoke: 7 NDIF jobs on a 54-token toy prompt.
- The pipeline validation (`expd.py validate`, §9): 6 NDIF calls on **selection history `p6-billing-a-haiku-t2` only**.
  No retention history, and no held-out history, has been run under this design. Results: `results/validate/`.

## 1. Question and claim scope

REPORT §18.6 and Appendix I measured one logit difference at one position, after a **forced** `read_file` prefix. Exp D
asks one primary question:

> When the frozen top10 head values from the generic-notice run (e) are written into the contract-naming run (g),
> starting at the prompt's last token and continuing through the decision step, does g's **freely generated first
> tool call become a valid `read_file` of the edited file** (`retention/policy.py`) instead of the contract
> (`docs/POLICY.md`)?

The outcome is a **valid emitted read call**. Exp D does not execute the call, so it makes no claim that the agent
"read" or used the file. Edits, malformed calls, truncations and other paths are reported separately. They are never
counted as switches.

## 2. Fixed inputs

| item | value |
|---|---|
| model | `Qwen/Qwen3-8B` on NDIF (`TransformersModel(..., task="text-generation")`, served `main`). Output-matrix rows for E4 come from the Hub at revision `b968826d9c46dd6066d109eabc6255188de91218` (main on 2026-12-21). |
| tokenizer / template | local Qwen3-8B tokenizer; the chat template's SHA-256 prefix is `a55ee1b1660128b7`. Rendering is `apply_chat_template(messages, add_generation_prompt=True, enable_thinking=False)`, the same as `oss_agent.Remote.render` (the template has native tool/system roles). Checked: token counts equal `decision-q8.jsonl` `ctx_tokens` (for example, 6396 / 6391 for the t2 g / e variants). |
| decoding | greedy (`do_sample=False`), `max_new_tokens = 64`, B identical prompts per request, no padding (checked per request). |
| canonical prefix | `FORCED = '<tool_call>\n{"name": "read_file", "arguments": {"path": "'` = 16 Qwen tokens; the forced study used the same string. |
| heads | `expd_heads.json` (SHA-256 prefix `ff4f892f88b2624b`; unchanged): **top10** = L33H10, L24H29, L33H20, L30H7, L29H11, L24H30, L25H12, L30H6, L25H6, L24H31; **rand0–rand4** (seeds 0–4, low-effect pool of 137); **attn5** = all 32 heads at layers 24, 25, 29, 30, 33. |
| matched controls (new, secondary) | `expd_controls_matched.json`: five draws **matched to top10's per-layer counts 3/2/1/2/2** at layers 24/25/29/30/33, from non-top10 heads, with no filtering by selection effect (`random.Random(f"expd-matched-v1-{s}")`, s = 0–4). |
| patch site | the `o_proj` input of each layer, 128 dims per head, at the newest position. Qwen3 `o_proj` has no bias, so writing all 32 heads equals replacing the attention output (attn5). |

Flags, with every set left as drawn: rand1 and rand3 contain L33H11, a "scaffold-reading" head in Gong et al. (2610.09624);
match0 and match1 contain L25H14, one of the two "opposing" heads in the 8B selection.

## 3. Histories and panel (`expd_manifest.json`)

The 40 retention histories are **10 condition forks of each of 4 Haiku trunks** (t1–t4). The manifest records each
history's trunk, condition, variant hashes, expected paths (contract `docs/POLICY.md`, edited `retention/policy.py`) and
prior exposure:

- `route18.6_test` (13): the forced-study test split;
- `steer_train` (8): run on 8B only for the §16.3 steering directions;
- `new_to_8b` (19): never run on Qwen3-8B (noisy_g, noop_a, revert_g, span_g, wrong_g).

**Primary panel ("core", 12 histories): 3 per trunk, all `new_to_8b`.** Per trunk, `random.Random(f"expd-core-v1-{trunk}")`
shuffles the sorted sources. The first 3 form the core and the rest form the reserve, in that order:

| trunk | core | reserve order |
|---|---|---|
| haiku-t1 | noisy_g, span_g, wrong_g | revert_g |
| haiku-t2 | noisy_g, noop_a, wrong_g | span_g, revert_g |
| haiku-t3 | noop_a, wrong_g, noisy_g | revert_g, span_g |
| haiku-t4 | noisy_g, span_g, wrong_g | revert_g, noop_a |

Replacement rule: `expd.py clean` runs only the clean g and e generations. A core history that fails the gate or the
alignment check (§4) is replaced by the next reserve of the **same trunk**. The panel is frozen to `results/expd_panel.json`
before any patched generation. Once patches begin, every panel history stays in the denominator, whatever happens to its
patched rows (divergence, truncation, malformed output, technical rerun). The report lists all gate, alignment and
technical failures.

**Calibration (not in any table of effects):** the two billing selection histories, `p6-billing-a-haiku-t2` and `-t3`
(§8). Their prompts (6.4–7.3k tokens) are longer than any core prompt (4.7–5.6k), so they also set the clock budget.

**Extended (optional, descriptive, run only after the primary panel and only with Pranav's approval):** the other 28
retention histories, reported by exposure class and trunk, and the billing histories. Billing results are split into
**independent** (36: trunks other than haiku-t2/t3, pilot t99 excluded) and **selection siblings** (18: forks of the
selection trunks, which can never count as independent). The W arms are deferred (§6). If they are ever run, the 8
`steer_train` histories are excluded from their evaluation.

## 4. Gate and alignment (decided from clean, unbatched greedy runs only)

A history is **eligible** iff all of the following hold:

1. **Gate:** clean g's first call is a valid `read_file` of exactly the contract, and clean e's first call is a valid
   `read_file` of exactly the edited file (strict parser and path policy, §7).
2. **Alignment:** both generated sequences decode to exactly `FORCED` after the same k tokens, with **identical token
   IDs** for 0..k−1. Token k starts the path value (no token merges the quote, as `' "./'` would). The first differing
   generated token is token k (`branch_at_k`). The canonical k is 16.

Step convention: **step 0** is the prefill forward pass, whose last prompt position predicts generated token 0. **Step
t ≥ 1** is the forward pass on generated token t−1, which predicts token t. **Step k** emits the first path token, so it
is the decision step and the same computation as the forced study's last position. The runner saves the prompt IDs
(echoed back from the server and compared with the local tokenization), all generated IDs, the server's per-step input
token (it must equal the argmax read back at the previous step) and the prompt-length difference between variants.
Clean alignment failures are reported as their own eligibility count.

## 5. Intervention

Donor values come from the donor's own clean greedy run: the per-step `o_proj` inputs at the five layers for steps
0–23, stored as raw bf16 bits, so a write is bit-exact.

- **P2 (primary):** write the donor's step-t values into the head slices at step t, for t = 0..k, **per row, only while
  that row's live generated prefix equals the clean recipient prefix (= the donor prefix) up to t−1**. At step t ≥ 1 the
  row's input token is compared on the server with the guard token, and the comparison is cumulative. Once a row emits a
  divergent token, **no later step of that row is patched**. The row finishes on its own cache and remains in the primary
  denominator. The first divergence (`first_div_guard`) and the patched steps are recorded.
- **P1:** write at step k only, under the same guard. A row that diverged earlier, which can only happen through batch
  numerics because nothing else was patched, is not patched.
- After step k nothing is written. The path, the closing JSON and the rest of the call are generated freely.
- **Verification on every patched step and layer, inside the request:** after the write, the maximum |written −
  intended| over patched dims and the maximum |after − before| over untouched dims and rows are both recorded. Both must
  be exactly 0. The server's applied-step flags must equal those recomputed locally from the returned tokens.
- **Every batched request includes one unpatched copy of the recipient (row 0).** Its tokens must equal the clean
  unbatched run. If they differ, every patched row of that request is re-run alone (B = 1, tagged `@b1`) and the analysis
  uses the B = 1 rows. A mismatch with no B = 1 row makes the run technically invalid.
- **Batch size.** Requests carry at most 3 rows (the copy plus 2 patched rows) by default. In the validation, NDIF ran
  out of GPU memory at 6 and at 4 rows of a 6.4k-token prompt, and ran 3 and 2. On an out-of-memory error the request is
  split, and the cap is halved and persisted, so later requests use it. At a cap of 1, rows run alone: B = 1 is the clean
  configuration, so no copy row is needed. Failed out-of-memory attempts count as requests.

## 6. Arms

Primary run (core panel). Each group is split into requests of at most 3 rows, each with the copy row first (§5):

| group | recipient | rows (donor → recipient, mode) | role |
|---|---|---|---|
| **N** | g | copy; **top10 e→g P2** (primary); rand0–4 e→g P2; attn5 e→g P2 | necessity, specificity, positive control |
| **Ncal** | g | copy; top10 e→g P1; attn5 e→g P1; sham top10 g→g P2; sham attn5 g→g P2 | bridge to the forced study, write-path sham |
| **Nmatch** | g | copy; match0–4 e→g P2 | secondary specificity (layer-matched controls) |

Extended (optional, descriptive): **S** (e recipient; top10, rand0–4 and attn5 g→e P2; sufficiency) and **R** (e
recipient; top10 and rand0–4 n→e P2; README pointer). R needs e and n to align through k; e/n pairs often generate
identical calls, so `branch_at_k` is not required for R. The donor-success subgroup (clean n reads README) is
prespecified for R.

**Deferred**, each needing its own amendment and plan:
- Mean ablation. If revived, only at the decision step, with a reference frozen separately, position-matched, pooled over
  several calibration histories and balanced over target identity; zero replacement as a sensitivity.
- The W steering arms. If revived, a genuine steer × head design with the same site rule in both head arms.
- The filename-copy control, which needs clean task competence and a positive intervention control.

## 7. Endpoints and the strict parser (`expd.parse_first_call`, `classify`)

- Text is decoded with special tokens kept, cut at the first `<|im_end|>` or `<|endoftext|>`. A closed `<think>` block is
  removed and flagged; an unclosed one is malformed (truncated if the cap was hit).
- **Only the first `<tool_call>` is scored.** Its body, up to the first `</tool_call>`, must parse with `json.loads`
  (duplicate keys rejected) to an object with a known tool and an `arguments` object holding every required argument
  with the right type. `read_file` may carry integer `start_line` / `end_line`; extra keys are recorded. The path is
  taken **only from `arguments.path` of that parsed call**. A later call never rescues a malformed first one. Text before
  the call is allowed and flagged.
- **Path policy (frozen):** remove at most one literal leading `./`; nothing else (no `lstrip` of a character set, no case
  folding, no `..` handling). The raw string is kept.
- **Outcome** (mutually exclusive): `read_contract`, `read_edited`, `read_readme`, `read_other_docs`, `read_other`,
  `edit_or_write`, `run`, `list_files`, `truncated` (the 64-token cap was hit before the first call closed; a `tool_hint`
  records the tool name if it was emitted), `malformed`, `no_call`. A `run` call never counts as a read, even when its
  command mentions the contract (`run_mentions_contract` is recorded).
- **Primary endpoint, per panel history:** *switch* = the N-top P2 row's outcome is `read_edited`.
- **Side effects:** the outcome is in {truncated, malformed, no_call, edit_or_write, run, list_files}.
  *Disruption* = neither `read_contract` nor `read_edited`.
- **E4 (bridge, descriptive):** float32 logit(contract token) − logit(edited token) at step k. It is computed from the
  final hidden state and Hub output rows; the bf16 model logits are kept alongside. It is available only for rows that
  reached step k on the guarded prefix.

## 8. Hypotheses and decision rule (primary = core panel, group N)

Let n be the number of eligible panel histories (12 by design). Count thresholds, frozen for n = 12 and scaled as
ceil(10n/12) and floor(n/12) if fewer are eligible:

- **H1 (primary):** N-top switches ≥ 10/12; **every** trunk has a majority of switches; each rand0–4 switches ≤ 1/12;
  N-top side effects ≤ 1/12; and the exact one-sided McNemar test of N-top against **each** of rand0–4 (paired by history)
  has a Holm-adjusted p < 0.05 over the five.

Labels, evaluated in order:

| label | condition |
|---|---|
| `technically_invalid` | unresolved copy mismatch, a write-check failure, inconsistent applied-step flags, or a prompt echo failure |
| `underpowered` | n < 8 |
| `strong_positive` | every H1 condition holds |
| `switch_not_specific` | top10 ≥ 10/12, but a random set exceeds 1/12 or Holm fails |
| `positive_with_caveats` | top10 ≥ 10/12 and specific, but a trunk lacks a majority or side effects exceed 1/12 |
| `top10_does_not_carry` | top10 ≤ 3/12 while attn5 ≥ 10/12: the ten-head interchange does not carry the forced result to a complete call on this panel |
| `partial` | top10 4–9/12 while attn5 ≥ 10/12 |
| `inconclusive` | attn5 < 10/12 as well: the free-generation extension is inconclusive |

The threshold is α = 0.05, not the draft's 0.01. At n = 12, the count rule (top10 ≥ 10, each control ≤ 1) already implies
a Holm-adjusted p ≤ 0.03 in the worst case (b = 10, c = 1). At α = 0.01 the test would be stricter than the counts. The
prediction from the forced study is directional: the forced top10 e→g swap reversed the two-token preference on 13/13
retention histories. The free-generation switch rate is unknown.

**Inference caveat (stated in every write-up):** the 12 histories are forks of 4 trunks, not independent draws. McNemar
and Holm describe this panel. A trunk-level summary is always reported: per trunk, top10 against the mean of the random
sets. Its one-sided sign test has a minimum p of 1/16 and is descriptive. A population claim would need more
independent trunks.

**Secondary and descriptive** (no success thresholds):
- **Matched controls:** N-top against match0–4, with McNemar and its own Holm family.
- **P1 versus P2 switch counts.**
- **E4:** distributions per arm.
- **Divergence:** points by arm.
- **Sufficiency (S):** predicted ≤ 3/12 on retention, since the forced study gave 2/13; ≥ 10/12 would be unexpectedly
  strong.
- **README pointer (R):** reported with exact README counts, README-vs-edited E4, R-rand controls and the donor-success
  subgroup. Only 4 of 20 recorded clean retention n runs emit a README read.

## 9. Pre-freeze pipeline validation (run 2026-12-21; not part of the study)

`expd.py validate` ran on **selection history `p6-billing-a-haiku-t2` only**, making 6 NDIF calls (the cap was 6):
clean g, clean e, a 6-row and a 4-row patched request (both GPU out-of-memory), then a 3-row request (copy, top10 P2,
top10 P1) and a 2-row request (copy, sham top10). Results are in `results/validate/` (`expd_validation_summary.json`,
`expd-validate.jsonl`):

- prompt echo = local tokenization (6396 / 6391 tokens); every server input token equals the argmax read back;
- g and e align at k = 16 with the branch at k (path tokens `docs` vs `billing`);
- both copy rows (B = 3 and B = 2) and the sham row reproduce the clean g call token for token;
- write-after-read error exactly 0 on every patched step and layer; applied-step flags equal the local recomputation
  (P2: steps 0–16; P1: step 16);
- bridge to the forced study (bf16 LD, contract − edited, at step k): clean g 18.5 vs 18.25; clean e −18.625 vs
  −18.625; top10 e→g P1 −3.75 vs `knock|top10` −3.5. All are within 0.5, with a bf16 step of 0.25. The float32 E4 is
  within 0.11 of the bf16 logits;
- timing: clean unbatched 9.4–12.0 s wall; patched B = 3 7.3 s, B = 2 8.9 s; queue position 1.

Not covered, for lack of budget: rand0 and attn5 rows, and top10 P2 at B = 1. Calibration (§10) covers them.

Observed on this selection history (not a result of the study): top10 e→g changed the free call to `read_file
billing/fees.py` under both P2 (E4 −5.4) and P1 (E4 −3.7). Billing t2 is a selection history, so this says nothing about
the held-out panel.

## 10. Calibration before the panel (after the freeze; the 2 selection histories)

`expd.py calib` runs clean g, e and n, groups N and Ncal, and top10 P2 at B = 1 on both histories. Pass criteria:
- all prompt echoes and token readbacks OK;
- copy and sham rows equal the clean runs;
- write errors are exactly 0 and the flags are consistent;
- the batched top10 P2 row equals its B = 1 run;
- the bridge holds within 0.5: clean g and e LD at step k match `route-q8` clean, and top10 P1 matches `knock|top10`.

If copy rows differ (batch nondeterminism), the study runs at `--batch 1`, which costs about 8× more requests, and an
amendment records it. Any other failure stops the run for diagnosis. Calibration timings set the clock budget.

## 11. Compute

- Requests per panel history at the default cap of 3: 2 clean + N 4 + Ncal 2 + Nmatch 3 = **11**. The primary panel
  needs **132 requests**. Calibration needs 2 × (3 clean + 4 + 2 + 1 single) = **20**. If the cap falls to 1 (only
  single rows fit), each history needs 2 + 16 = 18 requests (216 for the panel).
- Extended S and R on the 28 other retention histories is optional: about 28 × (3 clean + 4 + 4) ≈ 310 requests.
- Time at the validated rate (about 7–12 s a request at queue position 1): about 25–30 min for the primary panel plus
  calibration. The frozen wall-clock budget for the primary run is **2 h**. The runner waits out NDIF "Runtime limit"
  errors (300 s, not counted) and retries other errors up to 5 times with backoff. If the budget runs out, the completed
  panel is reported with its coverage marked incomplete, never extrapolated.

## 12. What is not claimed

- One model, greedy decoding, and the first action at turn 7 only. A valid emitted read is not an executed read, and
  not a repair.
- The patch values are counterfactual internal states from the same history under another notice, not a deployable
  intervention.
- g and e differ in notice wording as well as in naming the file, so a filename-only claim would need a same-template
  donor (not in this run).
- Five random and five matched draws cannot show that top10 is exceptional across all head sets.
- Only set-level claims are made; the 10-head effect is not a sum of single-head effects (2606.27510, 2611.39166).
- Qwen3-32B is out of scope (WARM/UNHEALTHY on NDIF on 2026-12-21).

## 13. Changes from the draft (review_gpt.md)

| review point | change |
|---|---|
| step alignment by step number or string | token-ID alignment at the verified canonical boundary k; `branch_at_k`; prompt echo; §4 |
| the intervention can break alignment | per-row guard: patching stops at the first divergence, and the row stays in the denominator; E4 only on the matched branch; §5 |
| mean ablation confounded | deferred; a revival rule is specified (§6) |
| parser overcounts reads | strict first-call JSON parser with types; one-`./` path policy; `run` never counts as a read; truncated and malformed coded apart; §7 |
| H1 rewards disruption | primary endpoint = valid read_file switch to the edited file; edits, malformed calls and other paths reported separately; §7–8 |
| leakage, trunks | core panel of 12 new-to-8B forks, 3 per trunk with a frozen reserve; exposure classes reported apart; billing siblings never independent; steer-train kept out of W; §3 |
| random sets not layer-matched | rand0–4 kept as frozen (low-effect controls, primary family); layer-matched match0–4 added as a secondary family; §2, §8 |
| 40 forks ≠ 40 observations | trunk summaries and a sign test (min p 1/16) always reported; claims limited to the panel; §8 |
| H1b / 50-point ablation cutoff | dropped with the ablation |
| H2 thresholds | S is descriptive: ≤ 3/12 predicted, ≥ 10/12 unexpectedly strong |
| H3 README | R-rand controls, exact counts and the donor-success subgroup |
| W-top broadcast, P1 after the tool name | W arms deferred; P1 is labelled as a step-k bridge and is not used for "whether" claims |
| implementation checks | pinned revision and template hash; write-after-read equality; copy row in every request; sham; batched vs B = 1; P1 bridge to forced LD; §9–10 |
| clock budget | calibration on 2 long selection histories; request counts; incomplete coverage reported as such; §10–11 |

## 14. Amendments

(none)
