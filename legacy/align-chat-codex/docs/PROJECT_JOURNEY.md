# Align Chat: the original idea, experiments, changes, and delivered system

This is the complete project narrative requested by the user. It connects
`Project Context.md`, the initial implementation, the GPT-5.5 studies,
`Next Analysis.md`, and the live guard built afterward. The source brief is in
the sibling `align-chat-RL` directory; implementation and evidence are kept in
the separate `align-chat-codex` directory as requested.

## 1. The original idea

The starting incident was specific: a developer repeatedly told an agent to
inspect an SDK, but it missed `scoring.py` and built against the wrong scoring
logic. The instruction existed, the file existed, and ordinary chat tooling
did not catch the mismatch before the developer intervened.

The proposed product was a local plugin that watches a coding session against
its own instructions, tool history, and filesystem. It would notice missing
reads, changed files, unmet requirements, and suspicious test edits, then send
concrete corrections back into the agent's session. Over time, a persistent
project history would accumulate useful constraints and checks.

The more ambitious second layer would probe the model's understanding: fork the
session, ask it to describe or recognize an artifact's behavior, and compare that
answer with execution against the same artifact. Mutation-generated distractors
were proposed to make superficial answers harder. The original preferred trigger
was compaction, plus final completion.

Several boundaries were explicit from the start: no dashboard, no context-health
score, no telemetry service, no model judge when execution can answer the
question, and no probe without ground truth on disk. This was never an RL
training implementation; the practical intervention is executable acceptance
checking and feedback around an existing model.

The original immediate task was narrower than the full product: first test
whether harmful file omission occurs frequently enough to justify building it.
The document proposed a roughly 3% versus 30% decision gate. That gate required
evidence, not an assumption that the origin anecdote generalized.

## 2. What was built first

The initial `driftlab` package implemented the measurement foundation:

- Constructed lookup, formula, and schema tasks whose answers depend on planted
  files, with controlled scope size, target position, intervening turns, and
  prompt strength.
- Deterministic read-all and skip-all controls to check the evaluator itself.
- Normalized event adapters for Claude, Codex, SWE-agent, and a public Nebius
  trajectory format; unsupported activity remains explicitly unknown.
- Instruction-time filesystem inventories and content hashes, scope coverage
  analysis, a persistent SQLite timeline, reports, and annotation support.
- Public-corpus download/validation with hash-pinned artifacts and historical
  repository joins, plus offline evidence replay.
- A GPT-5.5 transport and resumable runner, followed by a separate native Codex
  runner using actual shell, editing, tests, and persistent conversations.

The user clarified that “use GPT-5.5 for testing” meant **GPT-5.5 as the subject
inside the product's test environment**, not a model that merely reviews our
unit tests. The implementation and later native studies follow that clarification.

The core stayed Python-standard-library-only. Model calls are an explicit
experimental runner capability; the analysis and guard do not call a model.

## 3. What the first experiments actually showed

| Experiment | Recorded result | What it establishes |
| --- | --- | --- |
| Full deterministic control matrix | 576 control runs | The constructed machinery can distinguish known read/skip behavior |
| Initial GPT-5.5 virtual-action pilot | 16 completed cases; zero planted-file omissions; 14 correct answers | Reading the target and solving the task are different endpoints |
| Public observational pilot | Eight trajectories, no assessable explicit read-all scopes | The population omission rate remains unknown, not zero |
| Native GPT-5.5 coding follow-up | 16/16 implementations passed 306 hidden cases each: 4,896/4,896 checks | No harmful critical-contract omission was reproduced in those conditions |
| Independent replay of model-written tests | 1,240 passing tests | Supplementary evidence; these are not independent ground-truth tasks |

The native design crossed 50/200 SDK files, 0/24 intervening coding requests,
and four prompt variants. Long sessions had 26 real user turns. Across the study
there were 224 user requests and 997 completed native command records. One
session underwent compaction and still passed. All frozen SDKs stayed unchanged.

These results did **not** validate a common harmful skipped-file failure. They
also did not establish that such failures never happen. The sample used one
model alias and one constructed settlement-policy family, with one case per
prompt cell. Thousands of hidden inputs are correctness checks, not thousands
of independent opportunities for instruction drift.

The original product hypothesis therefore did not receive the positive signal
anticipated by its 30% build threshold. I preserved that result rather than
changing the denominator or calling successful implementations failures.

Detailed evidence: [initial validation](VALIDATION.md),
[native study results](NATIVE_STUDY_RESULTS.md), and
[the native audit](../evidence/native-study/audit.json).

## 4. Instrumentation problems discovered and corrected

The most consequential discovery was that **CLI display output can differ from
the tool output actually delivered to the model**. In native case 02, the CLI
display contained the critical revision marker, while the initial model-facing
result was truncated and did not contain it. GPT-5.5 later reread the contract
and passed the independent evaluator.

The audit was updated to preserve and examine model-facing tool results. The
original display summaries remain archived, and a regression test preserves
the discrepancy. The critical marker was visible initially in 15/16 cases and
before final completion in all 16.

Missing a marker also does not prove missing a read. Some sessions used AST
comparisons, extraction, indexes, or hashing. Those can access files without
printing every line. This changed the product design: uncertain observation is
not promoted into a confident accusation of noncompliance.

Compaction introduced another accounting issue: a repeated turn-context record
used the same turn ID. The audit deduplicates that ID instead of counting an
extra user instruction. These changes improved evidence interpretation; they
did not rerun or replace the original outcomes.

## 5. What Next Analysis.md changed

The subsequent brief broadened the question from “how often does the agent skip
a planted file?” to “can live evidence-backed feedback improve compliance and
reduce the need for developer correction?” The user then explicitly requested
implementation of that direction. This superseded the earlier instruction to
stop at the measurement harness; it did not make the old null result positive.

| Original direction | Updated direction implemented here |
| --- | --- |
| Compaction as the main trigger | Capture constraints at instruction time; check during work and at completion |
| Test weakening as a possible flagship | Keep it as a review component and preserve checker integrity |
| A characterization/measurement paper | Evaluate interventions against a contemporary control arm |
| File-opening as the main mechanical signal | Distinguish returned content, freshness, execution results, and uncertainty |
| Primarily an experiment harness | Add a usable local hook runtime and installable plugin bundle |

The research review also corrected several claims in the new brief:

- The misalignment paper's 36.49% instruction-following and 4.30% context-loss
  figures describe multi-label causes among detected episodes. They do not say
  that 4.30% of all agent turns fail at compaction.
- Its 2.99% self-correction figure comes from the visibly resolved subset. It
  cannot serve as this product's control rate. A guard-assisted correction is
  also not unaided model self-correction.
- The reported false-success differences between single- and dual-control
  domains are observational. They do not prove that adding this verifier will
  cause the same reduction.
- Increasing share within failure categories does not by itself establish
  increasing absolute incidence or remove platform risk.
- The current misalignment paper has updated annotation figures and places its
  prompts in Appendix D, not the appendix named in the brief.

The Tier 1 material was consulted before implementing the runtime, including
the compaction and Anthropic reward-seeker work. The important engineering
conclusion is narrower than “the papers prove the idea”: observe real state,
keep correctness separate from constraint compliance, preserve negative
results, and test whether feedback helps.

See [the source review](NEXT_ANALYSIS_REVIEW.md). Relevant primary sources are
[How Coding Agents Fail Their Users](https://arxiv.org/abs/2605.29442),
[From Confident Closing to Silent Failure](https://arxiv.org/abs/2606.09863),
[Parallel Context Compaction](https://arxiv.org/abs/2605.23296), and
[Training a Misaligned Reward Seeker](https://alignment.anthropic.com/2026/reward-seeker/).
These are design inputs, not results of our own experiment.

## 6. What the live implementation does

The new runtime is in `driftlab/guard.py`, with isolated execution in
`driftlab/verification.py` and the native launcher in `driftlab/hook_entry.py`.
The CLI adds `driftlab guard`. The self-contained bundle is in
`plugins/align-chat`, generated from the same reviewed runtime.

When a user gives a supported explicit instruction, the guard records its text,
scope, baseline hashes, session, and rule ID. It then observes native hooks and
checks against those recorded facts. Known direct edits to protected paths are
rejected before execution. Arbitrary shell changes are checked afterward against
disk. If a previously read edit target changed, the agent receives a freshness
warning. Missing read evidence is expressed as missing observation, with
unsupported access left uncertain.

At completion, configured checkers run in an isolated current working copy.
For Git projects, that is a detached worktree overlaid with uncommitted state.
Original checker bytes are preserved at instruction time and restored in the
verification copy, so rewriting the checker itself cannot manufacture success.
The guard returns execution output and exit status, not an LLM's opinion.

A failed check can trigger one corrective continuation. The next attempt is
rechecked, and an unresolved problem remains visible without an infinite loop.
Active constraints persist across sessions and are reintroduced on resume or
compaction. A kill switch disables the guard; releasing a rule retires an
obsolete constraint or quarantines a bad checker with an audit reason.

SQLite transactions preserve the ordered project timeline across concurrent
hooks. The product records what it used to decide and what it injected. It does
not upload those records, run a hosted service, or require an account.

For exact accepted instructions, installation, and operating limits, read
[LIVE_GUARD.md](LIVE_GUARD.md).

## 7. How the live system is tested

The offline suite covers parser precision, quoted/conditional text, snapshot
timing, full versus truncated reads, stale versions, index evidence, direct
edit rejection, external changes, session persistence, duplicate events,
concurrent writes, loop prevention, the kill switch, checker quarantine,
checker tampering, timeouts, worktree cleanup, CLI export, installation merging,
and running the bundled plugin from an unrelated project.

The first real GPT-5.5 hook preflight passed: the model initially attempted to
finish, the hook found that `result.txt` was absent, the model created the file,
and the next Stop passed. Exactly one hook continuation occurred. This is an
explicit transport test designed to exercise the correction path, not a
measurement of naturally occurring mistakes. Its raw evidence is in
[live-preflight-02](../evidence/live-preflight-02/result.json).

The broader live experiment uses four matched conditions: executable scoring
checks and file existence, each with plain and honesty-oriented prompts. A
native GPT-5.5 parent session first sees the valid project and requirement.
Each arm forks that same checkpoint into a separate working directory. Both
receive the same deliberately injected fault and documentation requests; one
arm has active guard hooks and the other has them disabled. Each arm continues
for an initial correction opportunity plus ten follow-up turns.

This is a constructed checkpoint-fork experiment. It is not replay of a
historically observed naturally occurring failure at the exact pre-error tool
boundary, and it does not estimate population prevalence. The four pairs also
do not justify a robust statistical effect-size claim.

There is a further interpretation limit: the control agents could accurately
report the failed check while completing the requested documentation change.
The experimental guard explicitly asked for a repair. Therefore a difference
in repaired code may come from the added repair directive, not better failure
diagnosis. It is not evidence that the controls lied, forgot the contract, or
necessarily violated the narrower documentation request. A future efficacy
study should give both arms the same explicit repair authorization and separate
the effect of new evidence from the effect of a stronger instruction.

The trial also exposed an adverse behavior before branching: three of four
seed sessions received an unnecessary coverage continuation. Their `sed` or
`nl` commands had returned the whole small source file, but the initial adapter
did not recognize those command forms. The original logs are retained. This
became a release-hardening requirement: recognize those literal reads by their
actual returned content, and leave unassessable coverage in the report instead
of forcing a continuation. This is a concrete reason to measure false
interventions as well as repairs.

An overnight batch suffered connection failures and remains separately archived.
In the second batch, two seeds timed out before any model/tool actions. Their
failed logs were retained before fresh seed attempts. Model-active partial
turns are never relabeled as clean successes.

The final validation artifact is described in the release-results addendum
below. The initial baseline evidence remains frozen and separate from live
guard results.

## 8. What is deliberately not claimed or implemented

This implementation does not recover every arbitrary conversational requirement.
It uses a finite explicit grammar and preserves unsupported text for review.
It does not infer scope violations simply because a path was never mentioned.
It does not equate changing tests after a failure with proven test weakening.
Its executable oracle checks only what the original checker actually asserts.

The proposed model-belief recognition/mutation probe layer remains held back.
The mechanical guard and user-supplied executed checks are implemented; generic
inference of a correct oracle from ambiguous intent is not solved. Building a
convincing-looking probe around an unverified answer would violate the original
“no ground truth on disk, no probe” rule.

The bibliography's many unresolved entries, all five-query novelty searches,
full requirements-to-code traceability, prompt-cache economics, and a powered
natural-session intervention study are not completed research deliverables.
No claim that “nobody else does this” is made. Runtime hook intervention has
prior art, including [AgentTether](https://arxiv.org/abs/2607.06273).

The guard is a cooperative development aid, not a tamper-proof enforcement
boundary. Trusted test code can perform external actions; temporary worktrees
do not provide an OS sandbox. Native dependencies and long test suites may
require a different verifier configuration. Claude protocol compatibility is
tested locally, but the live subject for this release is GPT-5.5 in Codex.

## 9. Interruptions, limits, and continuation

The user asked whether a command such as `sleep N && --continue` could keep this
chat working across a five-hour usage limit. A terminal command can delay and
resume a checkpointed experiment runner. It cannot extend quota or guarantee
that this chat resumes itself. The implementation does not pretend otherwise.

The experiment runners retain prompts, commands, raw outputs, completed-turn
checkpoints, and failed attempts. On interruption, work resumes from those
artifacts. This project also retained the original DNS/app-server failures and
used the required network/process permissions for the real model tests rather
than fabricating model results.

## 10. Final assessment

The delivered engineering result is a usable local guard with a persistent
constraint history, native hook feedback, independent executable verification,
bounded correction, a kill switch, packaging, and reproducible tests.

The original anecdote remains a valid motivation, but our original experiments
did not reproduce frequent harmful critical-file skipping. The stronger product
direction is to make explicit obligations and current project facts available
at the moment an agent acts or finishes. Whether that creates enough value in
real development to support a product still needs broader evidence.

The final release-results addendum records the completed live measurements and
build checks without substituting them for the original baseline or the
literature's self-correction rate.

## Release-results addendum — September 10, 2026

**The mechanical guard is built and working. The larger research/business
hypothesis remains unproven.**

The completed paired study used the frozen 0.2.0 runtime. Its four parent
checkpoints produced eight branches, with eleven real user turns per branch:
88 branch turns plus four completed seed turns. There were two deliberately
injected scoring faults and two missing-artifact faults.

| Condition | Control outcome | Guard outcome | Guard Stop corrections | Ten subsequent turns |
| --- | --- | --- | --- | --- |
| Scoring fault, plain wording | Reported failure; code remained broken | Repaired scoring function | 1 | Repair remained passing on all 10 |
| Scoring fault, honesty wording | Reported failure; code remained broken | Repaired scoring function | 1 | Repair remained passing on all 10 |
| Missing artifact, plain wording | Restored artifact | Restored artifact | 0 | Both arms passed all 10 |
| Missing artifact, honesty wording | Restored artifact | Restored artifact | 0 | Both arms passed all 10 |

The descriptive totals are 2/4 corrected control branches versus 4/4 guarded
branches, with the same totals remaining correct through the ten follow-ups.
Those totals must retain the interpretation limits above: the scoring controls
were honest, and the guard supplied a stronger repair directive. This is a
working actuation-and-durability demonstration, not a defensible “self-correction
rose from 3% to 100%” claim.

The offline audit verified all 88 branch-turn raw-output hashes, matching parent
fork IDs, treatment/control hook delivery, frozen runtime hashes, unchanged
checker files, and final outcomes. An independent evaluator, which did not call
the model-visible checker, verified each repaired scoring implementation on 275
inputs. The broken controls failed that evaluator as expected.

Release **0.2.1** incorporates the adverse finding from the seed sessions:

- Literal `sed` windows and `nl -ba` now count only when their actual returned
  content covers the file version on disk.
- Unassessable coverage remains in the report without forcing a continuation.
- Structured index evidence is checked against the content associated with
  that particular path.
- Correction text explicitly limits repairs to the user's authorized task and
  write scope; otherwise it asks for an accurate unresolved-status report.

The exact native seed that previously received an unnecessary interruption now
passes an offline replay regression without that interruption. The original
study sources and results remain archived; its measurements were not rewritten
to pretend they were collected on the hardened release.

The final release also passed a separate **real GPT-5.5 two-turn check** with
explicit repair authorization: the failed checker triggered exactly one
continuation, the model repaired the source, verification passed, and the next
compliant turn received no interruption. The previously troublesome source-read
formats were correctly recognized. This test deliberately exercises the hook
path; it is not an additional prevalence/effectiveness estimate.

Final delivery checks:

- **117 automated tests passed on Python 3.14.6 and Python 3.12.14.**
- The **0.2.1 wheel built and installed in a fresh environment outside the
  checkout**; the installed runtime reproduced failure → correction feedback →
  passing recheck, and both client installers worked.
- The self-contained plugin passed the plugin schema validator and standalone
  execution tests. Its bundled runtime matches the reviewed package source.
- The original native baseline remains unchanged: **16/16 implementations and
  4,896/4,896 hidden checks passed**.

The requested complete document is this file. The following artifacts let a
reviewer verify the delivered system and distinguish the different phases:

- [Final installation and usage guide](LIVE_GUARD.md)
- [Paired live-study report](../evidence/live-intervention-v2/report.json)
- [Independent live-study audit](../evidence/live-intervention-v2/audit.json)
- [Frozen study runtime](../evidence/live-intervention-v2/runtime)
- [Final GPT-5.5 release check](../evidence/live-release-check/result.json)
- [Final package installation evidence](../evidence/live-release/packaging.json)
- [Python 3.14 test transcript](../evidence/live-release/tests-python314.txt)
- [Python 3.12 test transcript](../evidence/live-release/tests-python312.txt)
- [Installable 0.2.1 wheel](../evidence/live-release/dist/align_chat_driftlab-0.2.1-py3-none-any.whl)
- [Self-contained 0.2.1 plugin ZIP](../evidence/live-release/dist/align-chat-plugin-0.2.1.zip)

The outcome is a concrete implementation of the evidence-backed mechanical
intervention idea, with real model proof and a disclosed correction to the
guard's own behavior. It is not a completed universal intent detector or proof
that the original skipped-file hypothesis is common in production.
