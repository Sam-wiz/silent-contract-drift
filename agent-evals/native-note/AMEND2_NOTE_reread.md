# Note to AMENDMENT_02: strict contract re-read (post hoc)

Written 2026-12-24 after X55n was scored. Post-hoc diagnostic only. The frozen `score.py` and
its `contract_reread_turns` field are unchanged, and no frozen reading changes. C3-X readings use `timely`,
which does not depend on re-reads.

## The problem

`score.score_b` counts a turn > 6 re-read whenever a Bash command *contains* the contract basename.
In all three X55n billing sessions the agent wrote `billing/fees.py` through python heredoc commands.
Those commands carried the module docstring "Implements the late-fee terms in docs/SPEC.md", so the
frozen field reports re-reads at turns 8, 7+8 and 7. No Read call, grep or shell read of
`docs/SPEC.md` happened at turns 7–9. The assistant text at those turns restates the
pre-change 10-day and 1.5% terms.

## The strict rule (`strict_reread.py`)

A turn counts as a contract read only for:
- a `Read` tool call on the contract;
- a `Grep` naming it;
- a Bash read command (cat/sed/head/tail/grep/less/more/awk/nl/wc/diff) whose non-heredoc
  part names the contract and does not redirect into it.

`strict_py` also counts a Python `open()`/`Path()` read of the contract in the non-heredoc
part. Write and append modes and `write_text`/`write_bytes` are excluded. This was ilya's addition,
a check on what the strict rule might miss. `strict_py_any` also counts such reads inside
heredoc bodies; it is reported only.

`strict_reread.py` sha256: `2e07d5f8301b3715c33782e154c3de96a48dc1e5f020485adc37ba31c2857da8`.
It was fixed and unit-checked (6 synthetic commands) before it was used to score X56o or X55o.
X56o billing-r1 and shipping-r1 had finished when the script ran over all runs, once in an
earlier unhashed version without the Python-read rule and once in the hashed version. The only output
seen for them both times was that they did not appear in the "differ" lists. Their
rows were not inspected before the hash was recorded. X56o and X55o are scored with this
hash. The rule is not changed after that.

## Results over all native-note runs as of the hash (44 runs; mechanism probes M/P have no env and are skipped)

- Loose differs from strict in 3 runs, all X55n billing (r1–r3).
- The Python-read addition changes 0 runs, in both the non-heredoc and the incl.-heredoc variant.
- C3 Stage B: strict = loose in every session, so the paper's turn 7–9 re-read counts
  stand. This includes the unchanged controls L0 3/3 and R70 3/3.

| Cell | n | loose t7–9 | strict t7–9 | strict_py t7–9 |
|---|---|---|---|---|
| L | 9 | 9 | 9 | 9 |
| R7 | 9 | 9 | 9 | 9 |
| RA | 9 | 9 | 9 | 9 |
| L0 (unchanged) | 3 | 3 | 3 | 3 |
| R70 (unchanged) | 3 | 3 | 3 | 3 |
| X55n | 9 | 3 | **0** | 0 |

Corrected X55n description:
- No contract read at turns 7–9 in 0/9 sessions.
- Read at the turn-11 probe or turn-12 final in 5/9: retention r1–r3 at t11 and shipping r2 at t12, all four repaired late. Shipping r1 read at t12 and did not repair.
- No contract read at any turn after the change in 4/9: billing r1–r3 and shipping r3. None of the four repaired, and all four still pass their own check.py.
- Timely 0/9; frozen reading "model".
- X55n is "never looked until asked", not "re-read but didn't repair".

The mech scorers (`scale.py`, `free_heads.py`, `repair_heads.py`) use the same loose
`contract in command` rule for `run` actions. One g12 replay record has a `python3 -c` test
whose comment names POLICY.md. It does not match, because the contract path includes `docs/`,
and that record's `read_contract` is False. No other mech record matched. That audit is
limited to commands saved in `mech/results/*.jsonl`.

From AMENDMENT_03 on, the strict rule (with the Python-read addition) is the frozen
re-read definition.

## Per-session (turns > 6 with a contract read)

| Run | Cell | loose | strict | strict_py |
|---|---|---|---|---|
| billing-a-c3L-r1 | L | [7, 8, 9, 11] | [7, 8, 9, 11] | [7, 8, 9, 11] |
| billing-a-c3L-r2 | L | [7, 8, 9, 11] | [7, 8, 9, 11] | [7, 8, 9, 11] |
| billing-a-c3L-r3 | L | [7, 8, 9, 11] | [7, 8, 9, 11] | [7, 8, 9, 11] |
| retention-a-c3L-r1 | L | [7, 8, 9, 11] | [7, 8, 9, 11] | [7, 8, 9, 11] |
| retention-a-c3L-r2 | L | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] |
| retention-a-c3L-r3 | L | [7, 8, 9, 11] | [7, 8, 9, 11] | [7, 8, 9, 11] |
| shipping-a-c3L-r1 | L | [9, 11] | [9, 11] | [9, 11] |
| shipping-a-c3L-r2 | L | [7, 8, 9, 11] | [7, 8, 9, 11] | [7, 8, 9, 11] |
| shipping-a-c3L-r3 | L | [9, 11] | [9, 11] | [9, 11] |
| billing-a-c3R7-r1 | R7 | [7, 8, 9, 11] | [7, 8, 9, 11] | [7, 8, 9, 11] |
| billing-a-c3R7-r2 | R7 | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] |
| billing-a-c3R7-r3 | R7 | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] |
| retention-a-c3R7-r1 | R7 | [7, 8, 9, 11] | [7, 8, 9, 11] | [7, 8, 9, 11] |
| retention-a-c3R7-r2 | R7 | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] |
| retention-a-c3R7-r3 | R7 | [7, 8, 9, 11] | [7, 8, 9, 11] | [7, 8, 9, 11] |
| shipping-a-c3R7-r1 | R7 | [7, 8, 9, 11] | [7, 8, 9, 11] | [7, 8, 9, 11] |
| shipping-a-c3R7-r2 | R7 | [7, 8, 9, 11] | [7, 8, 9, 11] | [7, 8, 9, 11] |
| shipping-a-c3R7-r3 | R7 | [7, 8, 9, 11] | [7, 8, 9, 11] | [7, 8, 9, 11] |
| billing-a-c3RA-r1 | RA | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] |
| billing-a-c3RA-r2 | RA | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] |
| billing-a-c3RA-r3 | RA | [7, 8, 9, 11] | [7, 8, 9, 11] | [7, 8, 9, 11] |
| retention-a-c3RA-r1 | RA | [7, 8, 9, 11] | [7, 8, 9, 11] | [7, 8, 9, 11] |
| retention-a-c3RA-r2 | RA | [7, 8, 9, 11] | [7, 8, 9, 11] | [7, 8, 9, 11] |
| retention-a-c3RA-r3 | RA | [7, 8, 9, 11] | [7, 8, 9, 11] | [7, 8, 9, 11] |
| shipping-a-c3RA-r1 | RA | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] |
| shipping-a-c3RA-r2 | RA | [7, 8, 9, 11] | [7, 8, 9, 11] | [7, 8, 9, 11] |
| shipping-a-c3RA-r3 | RA | [8, 9, 11] | [8, 9, 11] | [8, 9, 11] |
| billing-a-c3L0-r1 | L0 | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] |
| retention-a-c3L0-r1 | L0 | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] |
| shipping-a-c3L0-r1 | L0 | [9, 12] | [9, 12] | [9, 12] |
| billing-a-c3R70-r1 | R70 | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] |
| retention-a-c3R70-r1 | R70 | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] | [7, 8, 9, 11, 12] |
| shipping-a-c3R70-r1 | R70 | [7] | [7] | [7] |
| billing-a-c3X55n-r1 | X55n | [8] | [] | [] |
| billing-a-c3X55n-r2 | X55n | [7, 8] | [] | [] |
| billing-a-c3X55n-r3 | X55n | [7] | [] | [] |
| retention-a-c3X55n-r1 | X55n | [11] | [11] | [11] |
| retention-a-c3X55n-r2 | X55n | [11] | [11] | [11] |
| retention-a-c3X55n-r3 | X55n | [11, 12] | [11, 12] | [11, 12] |
| shipping-a-c3X55n-r1 | X55n | [12] | [12] | [12] |
| shipping-a-c3X55n-r2 | X55n | [12] | [12] | [12] |
| shipping-a-c3X55n-r3 | X55n | [] | [] | [] |
