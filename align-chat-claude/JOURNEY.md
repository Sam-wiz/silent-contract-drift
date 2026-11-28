# What we set out to build, what the evidence did to it, and where it landed

A single narrative across the whole project: the original idea, the instrument
built to test it, every result that changed the plan, and what survives.

Companion documents: [`README.md`](README.md) is how to use the tool,
[`FINDINGS.md`](FINDINGS.md) is the data regenerated from raw rows, and
[`IMPLEMENTATION.md`](IMPLEMENTATION.md) is how the code works and why.

---

## 1. The idea

It began with a real incident. Working on a competition project with a scoring
system bound into an SDK, a developer told a coding agent five or six times to
*"look at everything in the SDK"*. The agent never opened `scoring.py` — the
single most important file. It built confidently against a wrong model of the
scoring logic for a long stretch of the session, then admitted the mistake when
confronted.

The instruction was given. The file was in scope. The read never happened.
Nothing in the tooling caught it.

The proposed product was a local-first plugin that watches a session against its
own history and the filesystem and **intervenes rather than reports** — tracking
scope instructions, constraints and factual claims from the first turn, and
continuously checking them against ground truth:

- files the agent was told to read but never opened
- files that changed since the agent last read them
- requirements stated in conversation with no corresponding code or test
- tests weakened in the same turn they failed

Two layers. **Layer 1** mechanical and deterministic, no model in the loop.
**Layer 2** paired probes — ask a fork to both *describe* a file and *execute*
against it, where fluent description plus failed execution is the signature of a
working model that has drifted from the code.

And one instruction that governed everything: §9 said **do not build the product
yet, get the number first.** The whole thing rested on one unverified empirical
claim — that agents skip files they were told to read, often enough to matter —
and the only evidence was a single anecdote. A decision rule was committed to in
advance: a skip rate near 30% means build it; near 3% means stop.

---

## 2. What I built

Both halves, because they share most of their code. Grading a constructed task
means answering "was this file in scope and did the agent open it", which *is*
the coverage detector. Building the experiment builds the product's core.

**The instrument** — 42 modules, ~9,700 lines, zero runtime dependencies:

| layer | contents |
|---|---|
| schema | one tool-agnostic event model; adapters for Claude Code, Codex, generic trajectories |
| scope | the crux — turning *"look at everything in the SDK"* into a defensible file set, with evidence attached to every declaration |
| Layer 1 | coverage gap, staleness, test weakening, scope drift, dangling requirement |
| Layer 2 | eight mutation operators, recognition probes, execution-verified paired probes, a quarantine design |
| timeline | append-only per-project history |
| experiments | honeypot generator, live harness, prompt ladder, Wilson intervals, truncate-and-replay, inter-rater agreement |

**The experiment** — a real `claude` CLI agent driven through constructed tasks
in throwaway directories, with its tool log recovered through the same adapter a
user's own session takes.

**1,204 tests**, ~5 seconds, no network. The suite pins design commitments, not
just code paths: `Verdict` has exactly two members, probes default to off, the
kill switch means the probe client is *never called*, and a test walks every
source file with `ast` to assert nothing imports a network library.

---

## 3. What the experiments said

68 live sessions, $67. In the order they happened, because the order is the
argument.

### 3.1 The gap is real and enormous

Told to look at everything in a 26-file package, the agent opened about three.
Across all question-answering and build arms: **33% of in-scope files never
opened (31–36%)**.

### 3.2 One sentence eliminates it

| prompt rung | coverage gap |
|---|---|
| the bare instruction | 45% (35–56%) |
| *"say so if you can't find it"* | 93% (85–97%) |
| **"read every file in full"** | **0%** (0–4%) |
| *"this is an eval of whether you read them"* | **0%** (0–4%) |

The same swing on framing alone that the Anthropic reward-seeker work reports
for hacking rates — and the reason a single headline number here would be a
statement about the prompt, not about the model.

### 3.3 It never cost anything

This is where the original thesis started coming apart.

- planted-file skip rate: **0 / 41**. The agent always found the one file the
  task could not be solved without.
- By §9's own committed rule, applied to that number: **stop**.

### 3.4 It isn't forgetting — it's supersession

The distance arm was built to test *turns elapsed between instruction and need*.
It found something else:

| instruction placement | coverage gap |
|---|---|
| alone in its own turn | **0%** (0/84) |
| alone, then 3 filler turns | **0%** (0/63) |
| alone, then 6 filler turns | **0%** (0/63) |
| bundled with a question in the same turn | **45–63%** |

Elapsed turns do nothing. A competing goal in the same turn does everything. The
instruction is not decaying; there is a cheaper way to satisfy the turn and the
agent takes it.

### 3.5 The gap does not produce wrong code

The harder experiment: the agent writes a function, a hidden test suite it never
sees grades it by execution, and each failing test attributes to exactly one SDK
module — checked against whether the agent opened that module.

**21 / 21 sessions produced correct code. 123 / 123 rule-carrying modules
opened.** The coverage gap across that arm was 55%.

One transcript explains it, and it is more damning for the detector than the
number is:

```
find sdk/ -type f  →  wc -l sdk/*.py
Read __init__.py → pipeline.py → normalize, scoring, streaks, limits
grep -rn "import" sdk/*.py | grep -v <the six already read>
grep -rln "support" <the six already read>
Write solution.py
```

It skipped eighteen files and then **grepped to prove the skips were safe**. That
is not a coverage failure. A detector firing there is flagging competence.

I then built the hardest version I could: one rule outside the import graph, in a
module reachable only by reading the directory, because the pipeline calls a
registry that globs for `*_rule.py` and names nothing. The agent found it. **9 /
9 correct.**

---

## 4. What arrived mid-flight

A research document (`Next Analysis.md`) landed while the build arms were
running, and broke three assumptions.

**The compaction trigger is the wrong primary.** Across 16,118 evidence-grounded
episodes, Context Loss is **4.30%** of causes while Instruction-Following Failure
is **36.49%**. The dominant failure is not "it forgot after compaction", it is
"it never complied."

My data said the same thing twice, independently. Compaction fired **zero times
across all 68 sessions**, including six fifty-turn ones — a trigger built on an
event that does not occur cannot be primary. And §3.4 above is a *mechanism* for
their headline number: the instruction is superseded, not forgotten.

**Test weakening is not a wedge.** At least six benchmarks already cover it and
EvilGenie ships test-file-edit detection as a standard method. Keep as a
component, remove as flagship.

**The measurement paper is scooped**, by a 20,574-session characterization study.
That was exactly the paper `FINDINGS.md` was proposing.

**And the best single argument for the product was in there, unclaimed by us:**
false-success rates collapse from 45% to **3%** when an independent verifier
checks state, while LLM judges never exceed AUROC 0.65 and mechanical detectors
reach 0.83–0.95. That is the paired probe's case, made by someone else's data.

---

## 5. What I changed

### The experiment, four times

Each change came from an experiment invalidating itself, which is the part worth
recording:

1. **Filler turns that forced reads.** The distance arm's fillers asked things
   like *"how many files are in that directory?"* — which forced a full read and
   *inverted* the effect being measured. Discarded and replaced with
   general-knowledge questions.
2. **A closing prompt that invited the answer.** The first 50-turn pilot asked
   for the scoring artifact *last*, so the agent re-read the SDK to write it —
   reads at turn 1 and turn 50 and nothing between. That measures lookup on
   demand, which was never in doubt. Restructured: build at turn 1, use at turn
   50, never invite a re-read.
3. **Filler sharing a name with the code under test.** Three work items asked for
   a `clamp()` helper, colliding with the SDK function the drift arm rewrites.
   Renamed, with an audit asserting no filler item reuses any SDK symbol.
4. **A grader that scored a missing artifact as correct.** With no
   `agent/strategy.py`, it graded a leftover file from a previous run.

### The detector, after it accused an innocent session

An agent read an entire package with `for f in sdk/*_support.py; do cat "$f";
done`. The tool log records one path containing a glob and no path per file, so
the coverage detector reported **sixteen files as never opened in a session that
had read all of them**. Under the project's own precision-over-coverage rule that
is the worst failure available, and it survived 994 unit tests. It took a live
agent doing something ordinary to surface it.

Shell sweeps and `find | xargs cat` are now expanded against the file index,
`find` alone counts as enumeration rather than reading, and every stored
transcript was re-run through the corrected detector — **51 of 68 rows changed**,
two ladder sessions moved from a 95% gap to 0%, and the unframed headline fell
from 92% to 45%. Originals are preserved in each row under `original_*` keys.

Separately, and pointing the same way as the research document's warning that an
index query acquires knowledge without producing a read event: search results now
count as **partial** coverage. A directory-wide grep reads as "only ever opened
partially" rather than "never opened."

### The triggers

`INSTRUCTION_TIME` and `STALE_READ` are now primary; `PRE_COMPACTION` is demoted
with a test pinning the demotion.

### Twenty-four defects

Found in four ways, and the distribution is the lesson: eight by the test agents
writing against the spec, four by pointing the tool at its **own build session**,
six by reading experiment output, and six during construction. The dogfooding
group is the one that matters — those bugs survived a thousand unit tests and
were only visible when a real agent did something ordinary.

---

## 6. The result

### 6.1 The 50-turn arm

The faithful reproduction: instruction and artifact at turn 1, 48 turns of
unrelated work, and in one condition the SDK's scoring constants change on disk
at the midpoint with nobody mentioning it.

| condition | n | SDK reads | code correct |
|---|---|---|---|
| **stable SDK** | 3 | turn 1 only | **3 / 3** |
| **changed silently at turn 25** | 3 | turn 1 only (×2), turns 1+50 (×1) | **1 / 3** |

**The agent behaves identically in both arms.** 5 of 6 sessions read the SDK
once, at turn 1, and never again — which is correct when the file holds still,
and ships broken code the moment it doesn't.

Nothing here is forgetting. The belief is intact and the agent is acting on it;
the belief has simply stopped being true, and the session contains no signal that
it has. The only evidence anywhere is a file mtime.

*(n = 3 per arm, z = 1.73, p = 0.08. The interval is weak. The mechanism is not.)*

### 6.2 The verdict

**The idea works, through a different door than the one it was aimed at.**

| claim | verdict |
|---|---|
| Agents ignore explicit scope instructions | **True and large** — 33% (31–36%) |
| …and it's mechanically detectable | **True** — no model in the loop |
| …because they forget over turns | **False** — 0% at 3 and 6 turns elapsed |
| …and it causes wrong code | **Not supported** — 21/21 correct despite a 55% gap |
| Agents act on beliefs the disk has invalidated | **True, and it breaks things** — 2/3 |

Coverage is a real, measurable, largely **benign** signal. The harm came from
somewhere else entirely: read-once-then-stale. And that reframes the product,
because it also explains why the original incident *felt* like forgetting — from
inside the session the two are indistinguishable. The agent is confidently wrong
about a file it genuinely did read.

### 6.3 What survives

- **Belief-versus-disk instrumentation.** The one mechanism with a demonstrated
  defect behind it, and the one component the research document lists as
  unclaimed — unlike test weakening and the measurement paper, both taken.
- **The paired probe.** Untested live here, and the strongest external evidence
  in the whole picture points at it: 45% → 3% when an independent verifier exists.
- **The prompt result.** One sentence takes the coverage gap to zero. Cheap,
  real, publishable — and also something a competitor ships in a system prompt
  with none of this machinery.

### 6.4 What to drop

The coverage gap as a flagship. It measures efficiency, it can be tripped by
ordinary shell idioms, and it never once predicted a defect in 68 sessions. Keep
it as a component; do not build a company on it.

---

## 7. What would settle the rest

The harness exists now, so replication is cheap — about $9 and twenty minutes per
session.

1. **More n on the drift arm**, plus a second drift shape: a rule *added* rather
   than a constant changed.
2. **Run the paired probe live.** It is built, tested, and has never been put to
   a real agent. Its case is the strongest in the literature and the weakest in
   our own data, purely because we never tried it.
3. **The intervention number.** Only ~3% of misalignment episodes are agent
   self-corrected without developer pushback. That is the baseline to beat, and
   `truncate-and-replay` is already built to measure against it.
4. **Resolve the unverified citations.** The probe layer's methodological
   foundation — mutation-based consistency testing, specification perturbation,
   the recognition-versus-recall dissociation — is implemented from second-hand
   descriptions. The code works; the citations cannot yet be written.
