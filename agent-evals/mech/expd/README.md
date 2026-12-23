# Exp D: pre-registered free-generation replication (Qwen3-8B)

Copied here on 2026-12-23 so that the paper's Exp D claim can be checked from the repository.
The study was run on 2026-12-21 in a separate working folder (`mechD/`), which is not part of this repository.

| File | What it is |
|---|---|
| `PROTOCOL_EXPD.md` | The frozen protocol (sha256 `f7088be7...`, see `expd_freeze.json`). Section 14, Amendments: none. |
| `expd_freeze.json` | Freeze time (2026-12-21 14:39:59 +0530) and the sha256 of the seven frozen files. |
| `expd_heads.json`, `expd_controls_matched.json` | The top-10 head set, the random pool and the random and layer-matched control sets. |
| `primary_snapshot/` | The primary run as frozen at 15:05: raw rows (`expd-q8.jsonl`, 366 rows), panel, calibration, analysis and report. `SHA256SUMS` lists the original `results/primary_snapshot/` paths; strip that prefix to check it here. |
| `VERIFY_EXPD.md` | An independent offline recount of every primary number from the snapshot rows (verdict: confirmed with caveats). Paths in it refer to the original `mechD/` folder. |

Not copied: the runner (`expd.py`, `expd_analysis.py`; their hashes are in `expd_freeze.json`), saved activations,
and the verifier's two scripts, which hard-code local paths.
`extended/` holds the protocol's optional, descriptive extension to the other 28 retention histories (finished
23 Dec 2026 in two passes; the first hit remote out-of-memory errors that the runner retried at a smaller batch):
`expd-q8.jsonl` is the full results file (primary rows included; take the last row per key) and
`expd_extended_descriptive.txt` the tallies by group, arm and exposure. It is not part of the pre-registered test.
Groups: N = removal (named-notice recipient, generic-notice donor), S = the opposite direction (generic recipient,
named donor), R = a no-notice donor.
In S (last row per key, 28 histories), top10 sent 4/28 to the contract, attn5 moved 22/28 away from the edited file
(18 to the contract, 4 to other documents), and each random set moved 0/28. Six of the 28 attn5 rows ran at batch size 1, in the
retry after the out-of-memory errors; an earlier count of 18/28 (14 to the contract) left these six out.

Caveats, as in the paper: one model; 12 histories forked from 4 retention trunks, so the trunk-level sign test can
reach at best one-sided p = 0.0625 (two-sided 0.125); the 12 histories were new to Qwen3-8B but share trunks with the earlier retention hold-out;
the freeze-before-results order rests on local timestamps and hashes only (no commit or external timestamp before
the run). The outcome is an emitted first tool call, not an executed read or a repair.
