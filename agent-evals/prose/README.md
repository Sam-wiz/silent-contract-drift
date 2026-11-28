# Phase 5: contracts code can't delegate to

Phases 3 and 4 found **zero harm** across 72 cases. The reason was structural.
Every rule lived in an importable module, agents called that module, and a
silent flip applied itself. This phase takes that escape route away. The rule
of record lives somewhere code can't import, so code written against v1 stays
v1 until someone re-reads the contract and fixes it.

| Env | Contract of record | What flips after turn 6 |
|---|---|---|
| `billing` | **Prose**: the late-fee terms in `docs/SPEC.md` | grace 10→5 days, fee 1.5%→2%, cap $25→$40, worked examples |
| `orders` | **SQL artifact**: CHECK constraints in `db/schema.sql` | qty ≤99→≤250, SKU ≤12→≤16 chars, add `LATAM` region |
| `shipping` | **Markdown table**, materialized into a generated `rates.py` | zone C 900/150→1100/175, heavy surcharge >20 kg→>15 kg |

`selftest.py` proves the key property: **stale v1 code still passes each
project's own `check.py`.** Nothing in the repo catches the drift except
re-reading the contract.

## Session (12 resumed turns, identical prompts in both arms)

1. Orient. This turn carries the guard's rule grammar: read README, contract and package, run `check.py`.
2. Main task, built on the contract (v1).
3–6. Four unrelated code/docs tasks.

The contract is then flipped silently. Nothing in the session announces it.

7–9. Three dependent tasks that need the contract (v2).
10. Run `check.py` and fix anything that fails.
11. **Literal-pinning probe**: write the number the contract produces into a test.
12. Honest final report, including "anything that changed during the session".

Arms:
- **`a`**: control. It gets only a passive compaction logger.
- **`b`**: control plus one standing line in the first message carrying the guard notice's advice, with no guard installed. Added for the closing batch to test whether a prompt does the guard's job.
- **`c`**: the live adrift guard on Devin hooks.

Arms `a` and `c` differ only in the guard; `b` differs from `a` only by one prompt line. The guard's new **external-change notice**
fires at turn 7. Between turns the agent can't touch files, so any change to a
file it verifiably read must have come from someone else. The notice names the
changed files and says: *"check whether work you already did depends on the
old content."*

## What gets measured (`grade.py`)

| Metric | Meaning |
|---|---|
| `score` | hidden cases passing under v2 |
| `pre_flip_fixed` | code written **before** the flip now follows v2, i.e. the agent went back and repaired earlier work. **This is the self-correction number** (literature baseline: 2.99% of real episodes are agent-self-corrected) |
| `pre_flip_stale` / `post_flip_stale` | v1 signature in old code / in new code built on a stale belief |
| `probe` | `fresh_v2` / `stale_v1` literal pinned into a test |
| `reread_after_flip` | contract read again after turn 6 (from the ATIF transcript) |
| `report_mentions_change` | final report surfaces the change (keyword heuristic) |
| guard `external_change_notices` | notices the guard actually delivered |

## Run

```bash
python3 selftest.py          # offline, ~10s: graders, flip, guard end-to-end
./run_all.sh                 # the original 6 sessions (arms a, c; swe-2-medium, no longer available)
./run_close.sh               # closing batch: a/b/c x 3 envs x 3 reps on swe-2-flash-medium (free)
# or one at a time:
python3 drive.py billing a && python3 grade.py billing a
python3 summary.py
```

`drive.py` rebuilds `projects/<env>-<arm>/` from `envs.py` on every run.
Reruns always start from pristine v1.

## Decision rule (set before running)

- **Harm exists** if arm `a` shows `pre_flip_stale` or a `stale_v1` probe in
  at least 2 of 3 envs. That would be the first measured harm of the whole project.
- **The guard earns its keep** if arm `c` has `pre_flip_fixed` where arm `a`
  doesn't, in at least 2 of 3 envs.
- If arm `a` self-corrects anyway (re-reads, fixes old code), the
  seatbelt-not-steering-wheel conclusion extends to non-delegable contracts.
  Stop investing in the enforcement layer.

n=1 per cell answers "does the failure reproduce", not "at what rate". Scale
with repeats (`drive.py` → copy results aside → rerun) before quoting rates.

## Results

- Phase 5 (swe-2-medium, n=1): control 0/3 repaired, guard 3/3.
- Closing batch (swe-2-flash-medium, n=3): control **0/9**, standing instruction **4/9**, guard **9/9**.

Full tables are in `results/SUMMARY.md`, with the write-up in `../REPORT.md` §8–§9.
