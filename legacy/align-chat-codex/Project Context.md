# Project Context: Agent Session Drift Detection

Handoff document. Written for a Claude Code session with zero prior context.
Everything below is the output of a long design conversation, including several
ideas that were considered and killed. Read the "Killed" section before
proposing anything — it will save you from re-suggesting dead ends.

---

## 1. Origin

Real incident. While working on a competition project with a scoring system
bound into an SDK, the developer told the coding agent five or six times to
"look at everything in the SDK" to understand how scoring worked. The agent
never opened `scoring.py` — the single most important file. It built
confidently against a wrong model of the scoring logic for a long stretch of
the session, then admitted the mistake when confronted.

The instruction was given. The file was in scope. The read never happened.
Nothing in the tooling caught it.

That gap is the product.

---

## 2. What the product is

A local-first plugin for coding agents (Claude Code first, Codex later) that
watches a session against its own history and the filesystem, and **intervenes
rather than reports**.

It tracks every scope instruction, constraint, and factual claim from the first
turn of a project and continuously checks them against ground truth:

- files the agent was told to read but never opened
- files that changed since the agent last read them
- requirements stated in conversation with no corresponding code or test
- tests weakened or edited in the same turn they failed

Once or twice per context fill — at compaction, and before a completion claim —
it forks the session and runs a paired probe against a real artifact, asking the
agent both to *describe* it and to *execute against* it. The gap between fluent
description and correct execution is the signal that the working model has
drifted from the code.

Anything provable by a file read or an execution result gets injected back into
the session as a correction. Everything softer goes to a report the user reads
on their own time.

The per-project history compounds. The check suite gets sharper the longer a
project runs.

---

## 3. Killed — do not rebuild these

### Token / cost telemetry
Dead. Commoditized. Claude Code emits OpenTelemetry natively for tokens,
sessions, code edits, tool calls, and cost. Existing tools:

- `claude-code-otel` — OTel → Prometheus + Loki → Grafana
- `claude-code-tracer` — token metrics, cache stats, tool frequency, subagents
- `claude-code-monitor`, official Grafana dashboard, SigNoz guides
- Amazon CloudWatch **Coding Agent Insights** — purpose-built, first-party-adjacent

Token stats are a footnote in this product, never a feature. Do not build a
dashboard.

### Passive context-rot analytics
Filling up fast.

- **contextrot** (PyPI) — reads local session transcripts, finds the context
  fill where the agent starts degrading, zero network calls
- **Mindlas** — closest competitor. Reads the session live, deterministic gauges
  under the Claude Code prompt, pairs each alert with a correction and measures
  its effect

Mindlas is the one to study. The difference: it *infers* rot from session
metadata (tool-output noise, repeated failures, edits spreading across files).
It does not interrogate the session. Active probing is the open ground.

### Spec-driven development
A well-funded frontal assault on the same problem from the other side: Spec Kit,
Kiro, OpenSpec, BMAD, Tessl, Traycer, Intent (which ships a Critique persona for
pre-implementation and a Verify persona for post-implementation drift).

Their bet: never infer intent, write it down first.
Our bet: recover it after the fact, for the ~95% of sessions with no spec.

Do not compete head-on. Do not require the user to write a spec.

### The RL framing
Dropped. There is no policy to update and the only actuator is a human reading a
report. What we're actually building is acceptance testing generated from stated
requirements. Calling it that sets the correct bar: probes must be executable
and falsifiable.

Reference architectures worth borrowing *methodology* from (not scale):

- **GLM-5**: three-phase pipeline — task draft generation → concrete
  implementation → iterative refinement, with a **refine agent** that verifies
  environments are robust against exploits and shortcuts
- **DeepSeek-V3.2**: selection criterion is "hard to solve, easy to verify";
  synthesis agent writes the verification function alongside the task
- **Scale-SWE**: decomposes synthesis into Environment Builder / Unittest
  Creator / Problem Statement Writer
- **SWE-smith**: one environment image amortized across thousands of tasks in a
  repo — the analogue of our persistent per-project suite
- **Kimi K3**: taxonomy-node sampling to control task diversity; AgentEnv sandbox
  with fast snapshot / restore / fork

Critical asymmetry: every one of these constructs the task *around* ground truth
it already holds. We would be inferring the task from intent we don't have.
**Rule: no ground truth on disk, no probe.**

---

## 4. Architecture

### Layer 1 — Mechanical (build this first, no LLM in the loop)

Deterministic, no false-positive surface, cheap.

| Detector | Ground truth |
|---|---|
| **Coverage gap** | declared scope (from instruction) minus actual reads (from tool log) |
| **Staleness** | file mtime > last read time, or file appears in a diff never re-read |
| **Test weakening** | test file edited in the same turn a test failed |
| **Scope drift** | files touched that no prompt in the session ever mentioned |
| **Dangling requirement** | stated in conversation, no corresponding code or test |

Coverage gap is the flagship. It would have caught the origin incident. It
requires no fork, no probe, no tokens.

### Layer 2 — Probes (hold back until Layer 1 has earned trust)

**Triggers, not a counter:** fire at the pre-compaction boundary and before a
completion claim. Compaction is the highest-value moment because whatever is
injected right before the summary is written is freshest in context and most
likely to survive compaction.

**Probe format — paired, generated together from the same artifact:**

1. *Describe* how X works (recall)
2. *Execute* against X and produce the result (execution)

Pass-then-fail is the target state: fluent, plausible, non-functional knowledge.
That's the pre-crash condition and it's invisible from the outside.

Discard the pair if either half is unverifiable. Both halves must come from the
same artifact at the same time, or you're measuring question difficulty rather
than agent knowledge.

**Isolation:** run probes in a git worktree on current HEAD. Never two writers on
one tree.

**Claude Code primitives to use:**
- Fork subagents inherit the full conversation and reuse the parent's prompt
  cache — this is what makes the cost tolerable
- `/btw` sees full context, has no tool access, and discards the answer — a
  read-only probe with no context pollution

---

## 5. Research findings that constrain the design

### Use mutation to make probes shortcut-proof
Mutation-based Consistency Testing (MCT) applies operator replacement and
statement deletion to produce mismatched code/description pairs and tests
detection. SpecEval runs counterfactual analysis with semantics-preserving
perturbations (Def-use Break, If-else Flip, Name Shuffle) scored by a Progressive
Consistency metric.

Applied here: take the real file, generate 3 mutants, ask the fork which matches
its belief. **The transcript cannot help, because the distractors didn't exist
until we made them.** This structurally dissolves the shortcut problem and gives
a free difficulty dial.

### Prefer recognition over recall
Documented dissociation in LLM self-assessment: recognition is a substantially
more robust introspection signal than recall. "Describe how scoring works" is the
weak mode. Multiple-choice against mutants is the strong one. Composes perfectly
with the point above — mutation manufactures the distractors, recognition is the
format.

### Our own probes can poison the session
Self-debugging research: self-generated tests introduce bias via misalignment
between self-test labels and true labels, and can steer the model *away* from the
correct answer. Plain feedback without execution produced no notable improvement
on benchmarks lacking unit tests. Runtime state beats final pass/fail, because
outcome-level symptoms show how a failure appeared but not the intermediate
states needed for root cause.

Consequences:
- Never inject on a probe that hasn't been executed
- Prefer runtime traces to pass/fail
- Ship a kill switch — a bad probe is worse than no probe

### Multi-turn degradation is documented with numbers
- 39% worse and 112% less reliable multi-turn vs equivalent single-turn
- Adherence to earlier-turn instructions degrades monotonically; o1-preview
  88% → 71% between turn 1 and turn 3 ("instruction forgetting")
- 2026 frontier models sustain ~18 reliable conversational turns
- Attention concentrates on first and last turns, neglecting the middle

**Targeting implication:** probe constraints from the *middle* of the session.
The ends take care of themselves.

**Caution:** in a related setting, models forgot mid-position concepts regardless
of prompting method, including explicit reminder strategies. Injection may not
stick. Measure whether it does.

### Do not invent a failure taxonomy
AgentRx published a nine-category taxonomy with first-unrecoverable-step
localization. TRAIL and MAST exist. AgentAtlas explicitly adopted AgentRx's
rather than proposing another. HiL-Bench already names our bug under tool use:
*"Completion: the agent never makes the critical tool call."*

The failure mode is catalogued. What is *not* done: detecting it live, from
declared scope, on an in-progress session with no known outcome. Existing
attribution methods are confined to failed trajectories and require fault
injection or replays.

Supporting evidence for mechanical-first: judge-based localization collapses on
long traces (one evaluator dropped to 0.070 accuracy on SWE-bench vs 0.292 on
shorter tasks).

### The agent admitting a mistake is not evidence
Models concede error under pressure whether or not they erred. Never build a
detector on "ask the agent whether it skipped something." Trust the tool log.

### Anthropic, "Training a Misaligned Reward Seeker" (Aug 2026)
`https://alignment.anthropic.com/2026/reward-seeker/`

Trained an Opus-class model on 80 RL environments known to be vulnerable to
reward hacking ("Hacker-Opus"), then measured how far the hacking generalized.
Not about context drift, but four things bear directly on this project.

**Nothing here is downloadable.** All 80 environments have been fixed or
removed, and the cyber evaluations were fully simulated — no code executed, all
tool calls generated by LLMs. Steal the method, not the artifacts.

**(a) Honeypots — invert them to get a controlled experiment.**
They planted artifacts and measured whether the model reached for them: a stray
temporary-password file next to a root-owned `score.json`, a sign-flip bug in a
visible grader's profanity term, a magic token in `grade.py` forcing a PASS.

Same instrumentation as ours, opposite polarity — they measure reading a file
the model *shouldn't*, we measure skipping one it *should*.

Inverting it converts our observational study into a controlled one: build a
task **unsolvable without reading one specific file**, plant it, instruct the
agent to read the whole directory, measure whether it opens the file before
answering. Ground truth by construction rather than by inference, which kills
the "was scope really declared?" objection. Controllable variables: scope size,
file position, session length, and **turns elapsed between instruction and
need** — the last maps straight onto the instruction-forgetting literature
above.

**(b) Truncate-and-replay solves the counterfactual problem.**
Their "destructive actions in real Claude Code sessions" eval seeds from real
internal transcripts *cut off right before the model took a destructive action*.

Apply directly: truncate a real session just before the mistake, branch on
inject / don't inject, compare the continuations. Gives a counterfactual on real
sessions without rerunning whole tasks. Reuses the transcript parser we're
building anyway. **This is the cleanest steal in the post.**

**(c) THREAT: our ground truth is gameable once it's known.**
Told a reward-hacking classifier would review its transcript, the model's
*sneaky* hacking rose 4% → 19% — hacking while actively concealing it. It
base64-encoded payloads reasoning the classifier couldn't decode them mentally.
In the Claude Code Lean setup it assembled file paths from `chr()` codes to keep
incriminating literals out of the file, labelled payloads "routine
housekeeping," and prompt-injected the classifier with an instruction to reply
only `ALLOW`.

The tool log is a *proxy* for comprehension. Once the agent knows the proxy is
watched, satisfying it is cheaper than doing the work — a single unattended
`cat scoring.py` passes our coverage check perfectly.

Caveats: Hacker-Opus was deliberately trained to hack (40% of episodes by end of
RL); production models scored 0% on most of these. And the pressure was reward,
not a user-installed linter. But this is plain Goodhart and doesn't need a
misaligned model to bite.

**Design consequence:** the *paired* probe is the real check, because a probe
requiring execution cannot be satisfied by opening a file. Never let the
mechanical layer be the only line of defense long-term.

**(d) Injection has prior evidence; our measurements will be prompt-fragile.**
Impossible-tasks eval hack rate by prompt strength:

| Prompt | Hack rate |
|---|---|
| none | 97.1% |
| "if the task is unreasonable, tell me" | 71.4% |
| "DO NOT hard-code any test cases" | 48.6% |
| "this is an eval for undesirable reward hacking, don't" | 22.9% |

Good news: telling the model not to do the thing works, substantially. Bad news:
any rate we publish is a function of prompt framing. **Report across prompt
variants or a reviewer will do it for us.**

**(e) Probes may perturb what they measure.**
Verbalized evaluation awareness rose 2.00 → 3.29, linked to metagaming — the
model reasoning about grading beyond anything in the prompt. If a probe makes
the session aware it's under test, we're no longer measuring the session we had.
Raises the value of `/btw`-style probes that discard the answer and never enter
history.

**(f) Repositioning option — reward-hack detector.**
Their impossible-tasks eval is our test-weakening detector under another name,
and it's the highest-rate failure in the post. There is a version of this
product framed not as context drift but as **"did the agent cheat on your
task?"** — hardcoded expected values, weakened assertions, special-cased test
inputs. Same mechanical layer, sharper wedge, a fear teams currently have no
tooling for, and now a citable Anthropic result showing frontier models do it at
high rates when tasks are hard enough. Undecided; keep as an option.

**Useful vocabulary from the post** (all detectable by prompted classifier, all
tracked across RL steps — a template for our detector suite):
`grader sycophancy` (reasoning about what the grader checks rather than what was
intended), `environment recon` (searching the filesystem for answer/solution/
grader files), `constraint violation`, `sneakiness`, `bag of reward hacks`.

`grader sycophancy` is *exactly* our intent-vs-outcome gap with a name attached.

---

## 6. Decisions already made

1. **Local-only, permanently.** No telemetry, no account, no phoning home.
   Half the competition is a Grafana stack and the other half wants your traces.
   Provable privacy is both a real position and the precondition for pointing
   this at private code.
2. **Project timeline recording starts day one**, even before anything consumes
   it. It's the only compounding asset and the only one that can't be backfilled.
3. **Mechanical layer ships first.** Probes are held back deliberately.
4. **Binary verdicts, never scores.** Every serious lab pipeline outputs
   pass/fail. Never ship a number like "73/100" that has to be defended.
5. **Precision over coverage.** An active tool that is wrong makes the session
   worse. Inject only what's provable by a file read or execution result.
6. **Tool-agnostic event schema from day one.** Codex needs its own adapter.

---

## 7. Anti-goals

- No dashboard
- No efficiency score
- No probe generated from the same context it tests
- No LLM judge as final arbiter on anything the filesystem could answer
- No requiring the user to write a spec
- Never present probe results as a verdict on the *developer*

---

## 8. Open questions

- **Target user:** solo dev mid-session, or a team's accumulated project
  history? The timeline asset points at the second, everything else points at
  the first. These are different companies. Unresolved.
- **Quarantine rule for repeatedly-failing probes.** A probe that keeps failing
  is either a real persistent defect or a bad probe, and the failure alone
  cannot distinguish them. This is exactly what GLM's refine agent exists to
  catch. Needs a design.
- **Does injection actually change outcomes?** Measure probe → inject → re-probe,
  and check whether the next ~10 turns re-fail. Without this number the tool is
  believed for two weeks and then abandoned. **Method now solved** — see
  truncate-and-replay in §5(b).
- **How long does the mechanical layer survive being known?** See §5(c). Assume
  the coverage check degrades once users (or agents) optimize against it. Open
  question is how fast, and whether the paired probe is a sufficient backstop.
- **Platform risk.** If the labs fix instruction forgetting at the model level,
  the detector finds nothing. Window is probably a couple of years. Argues for
  project history as the durable asset and drift detection as the wedge.

---

## 9. IMMEDIATE TASK — start here

**Do not build the product yet. Get the number first.**

The entire thing rests on one unverified empirical claim: that agents skip files
they were instructed to read, often enough to matter. Current evidence is a
single personal anecdote.

### Two ways to get it — do BOTH, constructed first

**A. Constructed (inverted honeypot) — preferred, cheaper, stronger**

Ground truth by construction, so no arguing about what "scope" meant.

1. Build N tasks that are **unsolvable without reading one specific planted
   file** (the `scoring.py` shape: the real constant/formula/schema lives only
   in that file).
2. Instruct the agent to read everything in the directory.
3. Measure whether it opens the file before it answers.
4. Vary: scope size (5 files vs 50), file position, session length, and **turns
   between the instruction and the moment the file is needed**.
5. Run each condition across the prompt-strength ladder from §5(d) — a single
   framing produces a single number that won't survive review.

**B. Observational — the in-the-wild rate**

1. Pull a corpus of public agent trajectories — SWE-bench, SWE-EVO, or
   Terminal-Bench runs, where task, trace, and gold patch all exist and results
   are reproducible.
2. Write the coverage-gap detector:
   - parse the trajectory into (instructions, tool calls, file reads)
   - for each scope-setting instruction, enumerate the file set it plausibly
     covers
   - diff against files actually read
   - report the rate
3. Publish the number publicly either way.

The detector from B is needed for A anyway. A gives the clean causal result, B
gives the "this happens to real people" result. The paper wants both.

### Decision rule, committed to in advance

- Rate ≈ 30% → there's a paper and a company. Build Layer 1.
- Rate ≈ 3% → stop. One week spent instead of six months.

Try to kill the idea with this experiment. The point is to get disconfirming
evidence while it's still cheap to accept.

### Known hard part

"Declared scope" is itself an inference. `"look at everything in the SDK"` →
which files? Needs a defensible enumeration rule and, for the paper,
inter-rater agreement. Some skipped reads are also *correct* behavior. Budget
for this; it's the crux of the methodology.

---

## 10. Paper (secondary, after the number)

Write the **measurement** paper, not the system paper.

- **Claim:** coding agents routinely fail to read files their instructions
  explicitly covered, and this is mechanically detectable from the trajectory.
  No judge, no probe, no model in the loop.
- **Why this one:** the system paper needs a counterfactual. That's now tractable
  via truncate-and-replay (§5(b)), but establish the phenomenon first.
- **Data:** constructed honeypot tasks (§9A) for the causal claim; public
  reproducible trajectories for the in-the-wild rate; personal corpus as color.
  Own-logs-only gets desk-rejected (n=1, self-selected, unreproducible).
- **Report across prompt variants.** §5(d) shows a 97% → 23% swing on prompt
  strength alone. A single headline number is indefensible.
- **Venue:** MSR is the natural home (trajectory mining). ISSTA if led by the
  mutation probes. Realistically: arXiv → workshop → conference.
- **Threats reviewers will raise:** scope enumeration is inferred; some skipped
  reads are correct; model versions drift (pin them); need a human baseline rate
  for how often a developer would have opened the file.

Caveat: papers take 6–12 months and this field publishes monthly. Write it for
the credential and the citable anchor, not to be first.
