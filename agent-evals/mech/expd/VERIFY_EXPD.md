VERDICT: CONFIRMED WITH CAVEATS

> **Note added 2026-12-23 (repository copy).** The findings below are unchanged. Two statements describe the
> original `mechD/` folder, not this copy: the verifier scripts `verify_expd/recount.py` and `verify_expd/controls.py`
> are **not** in this repository (they hard-code local paths; see `README.md` here), and paths such as
> `mechD/results/primary_snapshot/` correspond to `primary_snapshot/` here. The verifier was an AI agent (Claude), not a
> human reviewer. The "extended run" mentioned below is the protocol's optional descriptive extension; it is not part of
> the pre-registered test. (Updated later on 2026-12-23: the extension is now released in `extended/` and reported
> descriptively in the paper. Its last row per key gives attn5 in the opposite direction 22/28 away from the edited
> file, 18 to the contract and 4 to other documents.)

# Independent verification of Exp D (Qwen3-8B pointer-head patching): primary result

Verifier: independent Claude agent, offline only. No NDIF or network calls were made and no model was run. The only
"model" asset touched was the local Qwen3-8B tokenizer (no weights), used to re-decode `gen_ids`. Run on
2026-12-23 00:16 IST. No existing file was modified. The verifier scripts are copied next to this report:
`verify_expd/recount.py` (independent parser, recount, McNemar and Holm; it does not import `expd.py`) and
`verify_expd/controls.py` (regenerates the control sets and the panel, and runs the leakage and exposure checks).

**Bottom line.** I re-derived every number in the claimed primary result from the raw per-row file
`mechD/results/primary_snapshot/expd-q8.jsonl`. I used my own strict parser, written from PROTOCOL_EXPD.md §7, on text
re-decoded from the token IDs. Every number reproduces exactly: decision `strong_positive`, top10 12/12, rand0–4 0/12
each, match0–4 0/12 each, both shams 0/12, attn5 12/12, 0 side effects, p = 0.000244 each and p_Holm = 0.00122. The
caveats below concern how strong the evidence is and how far the claim reaches, not errors in it.

## Checks

1. **Protocol hash and freeze order: PASS.**
   - `sha256(PROTOCOL_EXPD.md)` = `f7088be7657b8cb2693ee3648bdc53540d160890a880d933bef6f20a57a4586d`. This equals
     `expd_freeze.json` and the prefix f7088be7. All 7 frozen files (`PROTOCOL_EXPD.md`, `expd.py`, `expd_mock.py`,
     `expd_analysis.py`, `expd_heads.json`, `expd_controls_matched.json`, `expd_manifest.json`) still match their frozen
     hashes today. `.frozen_expd_37361.py` is byte-identical to `expd.py`. §14 Amendments reads "(none)".
   - Freeze `frozen_at` = 2026-12-21T14:39:59+0530. The protocol file mtime is 14:39:56, just before the freeze. The
     other frozen inputs date from 12:33–13:12.
   - Study rows (timestamps written by the runner): calibration 14:40:42–14:43:10 (42 rows), panel clean
     14:43:59–14:47:58 (24 rows), panel freeze (`expd_panel.json` `frozen_at`) 14:47:58, panel patch
     14:48:38–15:04:01 (300 rows). Phase flags in `results/.flags/` and `results/logs/queue_checks.log` agree. All of
     these come after the freeze, and every patch row comes after the panel freeze.
   - `results/primary_snapshot/SHA256SUMS`: all 7 files OK (run from `mechD/`). The snapshot jsonl (366 rows) is an
     exact byte prefix of the current `results/expd-q8.jsonl` (421 rows). The 55 later rows are the extended run, with
     different sources.

2. **Recount of every primary cell: PASS, 0 discrepancies.** The panel has 12 histories and 24 clean rows. Each arm
   has 12/12 rows, with none missing.
   - Gate: 12/12 eligible. Clean g = `read_contract` and clean e = `read_edited` under my parser. The first 16 token IDs
     are identical and decode to exactly the FORCED prefix, and the tokens differ at k = 16. Echo and token readback are
     OK on all 24 rows.
   - Per arm (switch = first call is a valid `read_file`, path `retention/policy.py` after removing at most one `./`):

     | arm | switch | side effects | outcomes |
     |---|---|---|---|
     | N-top (top10 e→g P2, primary) | **12/12** | 0 | read_edited 12 |
     | N-rand0 … N-rand4 | 0/12 each | 0 | read_contract 12 each |
     | N-attn (positive control) | 12/12 | 0 | read_edited 12 |
     | N-match0 … N-match4 (secondary) | 0/12 each | 0 | read_contract 12 each |
     | sham-top, sham-attn | 0/12 each | 0 | read_contract 12; token-identical to clean g |
     | N-top-P1, N-attn-P1 | 12/12 each | 0 | read_edited 12 |

   - Every decoded `gen_ids` equals the stored `text`. My outcome equals the runner's `outcome` on all 324 panel rows.
     All 12 N-top paths are exactly `retention/policy.py`.
   - Prefix guard: on every P2 patched row, the stored `patched_steps` equals my recomputation from the returned tokens
     and the guard (all 0–16; `first_div_guard` = null). `write_ok` is true, `werr_max` = 0, `flags_consistent` and
     `echo_ok` are true on every row.
   - All 108 copy rows reproduce the clean run token for token, so there are 0 copy mismatches.
   - Every trunk (t1–t4) has 3/3 switches, so the majority rule holds.

3. **p-values and Holm: PASS.** The protocol (§8) names the exact one-sided McNemar test, paired by history, with Holm
   over rand0–4. My own code gives b = 12 and c = 0 for top10 against every rand set: p = 0.5^12 = 0.000244141, Holm =
   0.00122070 (5 × p) for all five, so all are < 0.05. The matched family (secondary, its own Holm) gives the same
   numbers. The trunk sign test is 4/4, p = 0.0625, which the protocol labels descriptive. The frozen `expd_analysis.py`,
   re-run into scratch on the snapshot, reproduces the stored `expd_report.json` exactly (dict-equal). Re-run on the
   current jsonl, which now includes the extended rows, the primary block is unchanged.

4. **Head lists and controls: PASS.** The runner records only head-set names. It resolves them through `head_sets()`
   from the hash-locked `expd_heads.json` and `expd_controls_matched.json`, and `check_freeze()` blocks
   calib/clean/patch if either file changes.
   - top10 equals the top 10 of `selection_effect`, and `top20_by_selection_effect` equals the top 20.
   - Random pool: I rebuilt it from the stated rule and got 137 heads, matching the file. The `excluded` list matches.
   - rand0–4 regenerate exactly with `random.Random(s).sample(sorted(pool), 10)`.
   - match0–4 regenerate exactly with `random.Random(f"expd-matched-v1-{s}")` and per-layer counts 3/2/1/2/2. No control
     set overlaps top10.
   - Both control files predate the first study row: `expd_heads.json` 12:33 and `expd_controls_matched.json` 13:02
     (written by `expd.py manifest`, per `results/logs/expd.log` at 13:02:06), against 14:40. Both are seeded and
     deterministic, so they could not have been chosen after seeing results.

5. **Leakage: PASS.**
   - The heads were selected on billing histories `p6-billing-a-haiku-t2` and `-t3` (`expd_heads.json` "source"). The
     12 panel histories are all retention forks, and none is a selection history.
   - None of the 12 appears in `route-q8.jsonl` or `decision-q8.jsonl`, the prior 8B runs, which agrees with the
     manifest's `new_to_8b`. The panel equals my regeneration of the seeded core shuffle, and no reserve was used.
   - The manifest variant hashes and `contexts_sha256` match `wt_validate/agent-evals/mech/contexts/decision_t7.jsonl`.
   - Panel histories on trunks t2/t3 share 11–20 of about 60 messages with the selection histories. Those shared
     messages are generic boilerplate (system prompt, `run python3 check.py`, "check ok", "file updated"). The
     same-trunk overlap (20/65 for noisy_g-t2) is barely above the cross-trunk overlap (13–16), so this is not leakage.
   - The pre-freeze validation touched only billing-t2, as disclosed in §9.

6. **Dropped, retried or excluded runs: PASS.**
   - `expd_panel.json`: `ineligible` = [] and `replacement` = false for all 12.
   - No duplicate keys. Either way, `Store.rows()` is "first wins".
   - No `@b1` reruns and no OOM-split copy rows. `.batch_cap` is absent. Batch sizes are 3 (252 rows) and 2 (48 rows),
     as the 7/4/5-row group split predicts.
   - Request counts: 20 calibration (6 clean + 14 patched), 24 clean and 108 patched. These match §11 and STATUS.md.
   - No error, retry, OOM, mismatch or runtime-limit line appears in `phase_calib.out`, `phase_clean.out` or
     `phase_patch.out`. The only 4 backend errors in `expd.log` are at 15:19–17:55, in the extended phase. Retry and
     replacement rules are pre-specified (§3, §5, §11) and none was triggered in the primary run.

7. **Unit tests: 47/47 OK.** The command run was `venv/bin/python -m unittest discover -s tests` (4.1 s). Plain
   `python -m unittest` in `mechD/` runs **0 tests**, because `tests/` has no `__init__.py`. The tests created no files
   in mechD.

Also verified: calibration `results/expd_calib_summary.json` reports pass = True for both histories, with batched
top10 = B=1 and the bridge within 0.25 of the forced study. Not verified: the chat-template SHA and the Hub revision of
the output rows. Both would need network access or model files.

## Problems and caveats, ranked by severity

1. **Medium: the freeze-before-results proof is local and self-attested.** Ordering rests on file mtimes, on timestamps
   the runner wrote into its own rows, and on `expd_freeze.json` and `SHA256SUMS`. All of these are on the same
   machine, and none is anchored externally (no git commit, remote push or trusted timestamp). Everything is internally
   consistent, and nothing suggests tampering, but a sceptical outside reader cannot check the order independently. Fix
   for next time: commit or push the freeze file, or timestamp its hash, before the first study call.
2. **Medium (scope, pre-stated in §8 and §12): the evidence is 12 forks of 4 trunks.** The trunk-level sign test can
   reach at best p = 1/16. McNemar and Holm describe this panel, not a population. One model, greedy decoding, turn 7
   only. g and e also differ in notice wording, not only in the filename. The result is all-or-nothing (12/12 against
   0/12, and P1 alone also gives 12/12), which is clean but leaves no dose-response information.
3. **Low: rand0–4 come from a pool filtered to low selection effect.** That makes them easier controls by design. This
   is disclosed, and the unfiltered layer-matched sets (match0–4) are also 0/12, so the concern is answered on this
   panel.
4. **Low (process): `python3 -m unittest` as written finds 0 tests.** Discovery needs `-s tests`. STATUS.md's "47 tests"
   holds only for the discover form.
5. **Info: the live results file has grown since the primary run.** `results/expd-q8.jsonl` and `results/acts/` were
   appended by the extended run after 15:05. The primary claim should be cited from `results/primary_snapshot/`, whose
   checksums verify. Re-analysis of the grown file still gives the same primary block.
