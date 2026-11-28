# Project Status

_**Closed 2026-11-28; reopened 2026-11-29 for the paper.** Cross-vendor replication done (Claude Haiku, Codex gpt-6-luna); see `agent-evals/REPORT.md` §10._

## The hypothesis

> **Agents skip files they were instructed to read, often enough to matter.**

Source: `Project Context.md` §9. The decision gate: if about 30% of skips cause harm, build the product. If about 3% do, stop.

## What was done

| Phase | Where | Result |
|---|---|---|
| 1. Verified both implementations | `align-chat-claude` (adrift), `align-chat-codex` (driftlab) | 1,204 and 117 tests pass. Skipping is real (coverage gaps up to 93%), but skips never led to a wrong answer. |
| 2. Merged them | `align-chat-merged/` | 1,264 tests green. The guard runs on Claude Code, Codex and Devin. |
| 3. Short-session eval | `agent-evals/` (15 sessions, SWE-2 Max) | All hidden checks pass. The eval was too easy. |
| 4. Long-session eval | `agent-evals/` (6 × 50 turns, real compactions) | 11/11 everywhere, probe `fresh_v2` on all 6. The guard named the flipped file after compaction. |
| 5. Contracts code can't import | `agent-evals/prose/` (swe-2-medium, n=1) | Control stale in 3/3, guard repaired in 3/3. |
| 6. Closing batch | `agent-evals/prose/` (swe-2-flash-medium, 27 sessions) | **Control 0/9, standing instruction 4/9, guard 9/9** repaired their earlier work. Guard vs control p = 4×10⁻⁵, guard vs instruction p = 0.03. |

## Final verdict

- **Original hypothesis: rejected as stated.** Skipping is real but harmless when rules live in importable code (0/72), because agents call the rules module and a change applies itself.
- **Refined finding: confirmed and replicated.** When a prose, SQL or doc contract changes silently mid-session, agents keep the old version every time:
  - 12/12 control runs across 2 models stayed stale.
  - All of them still passed the project's own checks.
  - At least 7 of the 17 runs that stayed stale (control and standing-instruction arms) claimed nothing had changed.
- **Intervention: works, and timing is what matters.** A hook-based, model-free notice at the next prompt raised repair of earlier work from 0/12 to 12/12. The same advice as a standing instruction reached only 4/9. It never blocked anything and produced no false alarms.
- **Product read:** a stale-contract notifier, not a file-read enforcer. The mechanism itself is now published prior art (Concord, arXiv 2610.05281), so treat it as a feature, not a product moat.

## Paper decision

**Worth a short workshop paper. Not a main-conference paper.**

The core mechanism is already published. Concord (Oct 4, SOSP AgenticOS workshop) detects changed sources and reconciles them, and SWE-Shift (Oct 23) shows 17 agents degrade under mid-task changes. What's still new here:
1. **Silent, out-of-band** changes to contracts that aren't code. Concord only detects changes made through `apply_patch`.
2. **Repair of the agent's own earlier work** as the metric.
3. **False self-reports:** agents claim nothing changed while passing their checks.
4. **Event-timed notice vs the same advice as a standing instruction:** 9/9 vs 4/9.
5. **The contrast:** harm appears only when the contract can't be imported (0/72 vs 12/12).

Weaknesses a reviewer will raise:
- Both models are from Devin's SWE-2 family.
- 3 constructed environments.
- 12-turn sessions.
- One notice wording.

**Minimum to make it submittable:** replicate arms a/b/c (n=3) on one model from a different vendor. The guard hooks already work for Claude Code and Codex. That's about 27 short sessions, likely a few dollars on a cheap paid model, so it needs the user's go-ahead. Without it, keep this as an internal report.

## Key files

| Path | Contents |
|---|---|
| `agent-evals/REPORT.md` | Full report. §8 is Phase 5, §9 is the closing batch, prior art and verdict |
| `agent-evals/prose/` | Eval: README, selftest, driver, grader, `run_close.sh`, `results/SUMMARY.md` |
| `align-chat-merged/` | Maintained implementation (guard: `src/adrift/guard.py`) |
| `AGENTS.md` | Handoff for Codex and Claude |
| `ANALYSIS.md`, `Next Analysis.md`, `Project Context.md` | Phase 1 verdict, evidence base, original plan |
