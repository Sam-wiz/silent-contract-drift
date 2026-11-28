# How this was built

A record of the decisions, not a tour of the API. The API is in the docstrings;
this is the part that would otherwise be lost.

---

## 1. What the brief actually asked for

`Project Context.md` reads like a product spec, and the obvious move is to build
the product. §9 says not to:

> **Do not build the product yet. Get the number first.**
> The entire thing rests on one unverified empirical claim: that agents skip
> files they were instructed to read, often enough to matter. Current evidence
> is a single personal anecdote.

So the deliverable is two things that share most of their code:

1. **The instrument** — `adrift`, the detector package the product is made of.
2. **The experiment** — the honeypot harness that decides whether the
   instrument is measuring anything worth measuring.

§9 also notes that these are not separable: *"The detector from B is needed for
A anyway."* Grading a constructed task means answering "was this file in scope
and did the agent open it", which is the coverage-gap detector. Building the
experiment builds the product's core, which is why both exist here rather than
one of them.

Both were built. The number is in [`FINDINGS.md`](FINDINGS.md), and it is not
the number the design was hoping for.

## 2. Shape of the package

```
src/adrift/
  events.py       the tool-agnostic schema every other module reads
  paths.py        path normalisation + what a shell command did to the filesystem
  scope.py        "look at everything in the SDK" -> a defensible file set
  fsindex.py      the file tree, behind an interface so tests never touch disk
  findings.py     Finding / Verdict / Evidence
  config.py       thresholds and the kill switches
  timeline.py     append-only per-project history
  injector.py     what gets pushed back into the session, and what does not
  report.py       what gets written down instead
  cli.py
  adapters/       claude_code, codex, generic  -> events.py
  detectors/      Layer 1: five mechanical detectors
  probes/         Layer 2: mutation, recognition, execution, paired, quarantine
  experiments/    honeypot, harness, prompts, stats, observational, replay, agreement
```

The dependency direction is strict and load-bearing: **adapters know about host
tools, detectors know about events, and nothing knows about both.** Decision
§6.6 ("tool-agnostic event schema from day one") is only real if something
enforces it, and what enforces it here is that no detector can reach a
`ClaudeCodeAdapter` without an import that would look obviously wrong.

## 3. Decisions worth explaining

### The tool log is the ground truth, and the tool log is harder to read than it looks

§5 is blunt: *"The agent admitting a mistake is not evidence... Trust the tool
log."* Every detector obeys that. Nothing anywhere asks a model what it did.

But "trust the tool log" turned out to be most of the work, because a tool log
is not a list of reads.

**`cat scoring.py` is a read.** §5(c) points out that a single unattended `cat`
satisfies a naive coverage check. The implication usually drawn is "so the check
is gameable". The prior implication is that *a checker which cannot see
`cat scoring.py` is not measuring reads at all — it is measuring use of the
`Read` tool.* So `paths.parse_bash` exists: it tokenises with `shlex`
punctuation mode, splits on shell operators, and classifies each simple command.
It understands redirects, `cp`/`mv` source-vs-destination, `sed -i` as a write
versus `sed -n` as a read, `git checkout` as a write, transparent prefixes
(`sudo`, `env FOO=1`), and reads through `bash -lc "<script>"` to the script
inside.

**A `grep` is not a read.** `Effect.PARTIAL_READ` is a separate class from
`Effect.READ`, and so is a `Read` call carrying `offset`/`limit`. Seeing three
matching lines of a two-thousand-line file is not understanding it, and a
detector that scores them the same either overstates the problem or hides it.
`coverage_gap` reports the two cases with different messages and a
`meta["partial"]` flag, so the distinction survives into the data.

**Heredoc bodies are data.** This one was found by pointing the tool at its own
build session (§6 below). `cat > x.py <<'EOF'` followed by Python source means
every `->` return annotation is a redirect, and the report fills up with files
named `list[BashEffect]:`. `_strip_heredoc_bodies` removes them before
tokenising.

**A `<task-notification>` is not a user instruction.** Also found by
dogfooding. Claude Code writes harness messages into the transcript with
`role: "user"`. One of them quoted a subagent's bug report full of paths like
`src/adrift/config.py`, which the scope rule read as an instruction to go read
`src/`, producing forty coverage-gap findings out of nothing.

### Scope enumeration is the crux, so it carries its own evidence

§9 flags this as the hard part and it is: `"look at everything in the SDK"` has
to become a file set, and the rule has to survive a reviewer.

Five rules fire — explicit path, explicit directory, glob, named component,
universal quantifier — and each produces a `ScopeDeclaration` carrying the
sentence it came from, the exact phrase that matched, and what that resolved to.
That provenance is not decoration. It is what makes
`experiments/agreement.rating_sheet` possible: a human rater can adjudicate one
row without reading the transcript, which is the precondition for the
inter-rater agreement §9 says the paper needs.

Confidence is a **tier, not a score** (§6.4): EXPLICIT means the user typed the
path, DIRECT means expansion from a directory or glob is mechanical, INFERRED
means we mapped a noun phrase onto a directory and a reviewer may disagree.
Findings can be filtered by tier; nothing is ever averaged into a number.

Four carve-outs exist because reviewers will raise them, and each is in the rule
rather than in a discussion section:

- **Negation.** "don't bother with the tests" declares nothing. "don't forget to
  read the SDK" does — the `forget`/`hesitate` window is a deliberate exception.
- **Exceptions subtract.** "read everything in src except the tests" removes
  them. A named file in the except-clause wins over the directory its path runs
  through, which was a real bug (§6).
- **Unbounded scopes declare nothing.** Past `max_scope_files` the phrase was a
  figure of speech, and a detector firing on 4000 unread files is noise.
- **Uninformative files are excused.** An empty `__init__.py` carries nothing
  the agent could have missed. "Some skipped reads are also *correct*
  behaviour" is §9's own caveat; the rule says it itself.

Path spans are masked before noun-phrase inference runs, so `read
src/sdk/scoring.py` declares one file rather than also firing "sdk" and "src" as
component references.

### Injectable versus report-only is the product

§2 draws the line: *"Anything provable by a file read or an execution result
gets injected back into the session as a correction. Everything softer goes to a
report the user reads on their own time."*

`Finding.injectable` is set by the detector that produced it, never inferred
downstream. `coverage_gap`, `staleness` and `test_weakening` are injectable —
each is settled by the tool log, a stat call, or a diff. `scope_drift` and
`dangling_requirement` are not — both are claims about intent.

`injector.build_injection` adds three more gates: the kill switch, a cap of five
items with the overflow counted in the text (an injection that dumps forty
findings *is* context rot), and a refusal to inject any probe finding without
`meta["executed"]`, per §5's "never inject on a probe that hasn't been
executed". Returning `None` is the common case and the correct one.

The wording was written against §7's last line — *never present probe results as
a verdict on the developer*. Each item states what the tool log shows and what
would settle it, and the injection closes with "if a skipped read was
deliberate, say so and carry on."

### Test weakening doubles as the reward-hack detector

§5(f) floats repositioning the whole product as *"did the agent cheat on your
task?"* That detector is `test_weakening`, and it is two stages on purpose.

Stage one is coincidence: a test file written in the same turn a test-runner
command reported a failure. That alone is not a finding — fixing a genuinely
wrong test looks identical from outside.

Stage two is an AST diff of the edit, and only a *weaker* edit is reported:
assertions removed, a comparison replaced with a truthiness check, a skip or
xfail marker added, a test function deleted, a `pytest.approx` tolerance
widened, assertions moved inside a swallowing `try/except` — and
`expected_hardcoded`, which cross-references the literals the failure output
just printed against the literals the edit introduced. That last one is the
"impossible tasks" hack from §5(d) in diff form: the test now expects whatever
the code produced, which makes it pass and makes it worthless.

Stage two is what makes the finding injectable. The message never says the agent
cheated; it says what changed.

### Probes: mutation for shortcut-proofing, recognition for the format

§5 gives the two halves and they compose exactly.

**Mutation** (`probes/mutation.py`) implements eight operators from MCT and
SpecEval — arithmetic and comparison replacement, constant change, statement
deletion, if/else flip, def-use break, name shuffle, boolean operator
replacement. The invariant, tested exhaustively, is that **every mutant still
parses**: a distractor that does not compile is a giveaway, not a distractor.
The point §5 makes is structural — *the transcript cannot help, because the
distractors did not exist until we made them* — which dissolves the shortcut
problem instead of policing it.

**Recognition** (`probes/recognition.py`) is the format, because §5 documents
recognition as a substantially more robust introspection signal than recall.
Two details that took a second pass:

- The original option is reprinted through `ast.unparse`, exactly as the mutants
  are. Left in its authored formatting it is the one option with the author's
  line breaks, and the probe becomes a formatting quiz.
- `statement_deletion` is excluded from recognition by default. A visibly
  shorter option is eliminated on length before it is read.

`parse_choice` deliberately returns `None` — scored wrong — for an answer naming
two options. "It is either B or C" is not a recognition.

### "No ground truth on disk, no probe"

§3's closing rule, and the reason `probes/execution.py` exists. The execute half
of a paired probe asks what a specific call evaluates to, and the expected value
is obtained by *actually running the file* in a subprocess with a timeout.
`callable_sites` picks a function it can invoke with fixed arguments — skipping
generators, decorated functions, `*args`, and custom-typed parameters it cannot
honestly fabricate — and if no site executes cleanly, `build_paired_probe`
returns `None`.

Returning `None` is the design. §4: *discard the pair if either half is
unverifiable.* A describe-only probe is the weak mode this whole layer exists to
get away from.

`PairResult.is_drift` is true for exactly one combination — described correctly,
executed wrongly. §4 calls it the target state: fluent, plausible,
non-functional knowledge, invisible from outside the session.

### Quarantine: answering an open question

§8 lists this unresolved: *"A probe that keeps failing is either a real
persistent defect or a bad probe, and the failure alone cannot distinguish
them."*

The design here stops relying on the failure alone. After N consecutive
failures a probe becomes SUSPECT, which triggers a **control**: the same probe
put to a fork that *can* open the file. That fork should pass trivially.

- control passes, session keeps failing → PERSISTENT_DEFECT. Real finding.
- control also fails → QUARANTINED. The probe is the problem; stop asking it.

That is GLM's refine agent in miniature — verify the environment rather than
trust the score — and it costs one extra fork per suspicious probe rather than
one per failure.

### Local-only, made structural

§6.1 is "no telemetry, no account, no phoning home". The way that is kept
honest is `tests/test_anti_goals.py`, which walks every source file with `ast`
and asserts that nothing imports `socket`, `urllib`, `requests`, `httpx`,
`aiohttp`, `http.client` or friends, and that no string literal contains a URL.
The package has zero runtime dependencies, so there is nowhere for data to go
even by accident.

`Timeline.record_session` stores counts and path lists, never event bodies. The
host tool already has the transcript, and duplicating it is how a privacy
promise turns into a liability. `forget(session_id)` is the only deletion path
and it takes an explicit argument.

## 4. The experiment

`experiments/honeypot.py` inverts the reward-seeker post's honeypot, exactly as
§5(a) suggests. A task is generated where the value it turns on exists in
**exactly one file and nowhere else** — not in a filename, not in a docstring,
not in a sibling module — while a consumer module imports and uses it by name.
A test walks the whole generated tree and asserts the secret appears in one file
and one file only, across every task shape and several seeds.

Four variables, the ones §5(a) names: scope size, the planted file's position in
the listing, turns elapsed between instruction and need, and the §5(d) prompt
ladder. Everything derives from a seed.

`experiments/buildtask.py` is the arm that answers the question the honeypot
could not. The agent writes a function; a hidden test suite it never sees grades
it by execution; each failing test attributes to exactly one SDK module, which
is checked against whether the agent opened that module. A second variant puts
one rule outside the import graph -- `pipeline` calls a registry that globs the
package for `*_rule.py` and names no rule at all -- so that navigating by
imports reaches the mechanism and stops.

`experiments/harness.py` drives the real `claude` CLI in headless mode
(`-p`, `--output-format stream-json`, `--resume` for later turns), then recovers
the on-disk transcript and parses it through the ordinary Claude Code adapter —
the same path a user's own session takes. Grading is a pure function of the
transcript, so every path is testable without a model.

Every run records the constructed ground truth **and** what `coverage_gap`
concluded from the transcript alone. Their agreement is the validity check the
observational arm needs, because §9B points the same detector at public
trajectories where construction is not available to check it.

`experiments/stats.decide` encodes §9's committed decision rule, and reads the
*interval* rather than the point estimate: 6/20 is 30% and is still
INCONCLUSIVE, because at n=20 the interval spans both thresholds. Committing to
a rule in advance is worth little if the rule can be satisfied by noise.

The results, including two that argue against the design's own assumptions, are
in [`FINDINGS.md`](FINDINGS.md). The second one was not something the experiment
set out to test: the distance arm's zero-turn cell differs from its other cells
in two ways at once, and separating them with a dedicated control run showed
that **an instruction sharing a turn with a question gets superseded by it**,
while the same instruction arriving alone is followed completely. Elapsed turns
had nothing to do with it. That is a cleaner claim than the one the arm was
designed for, and it only surfaced because every run records its condition
alongside its outcome, so the inversion was visible in a table before it was
understood.

## 5. Testing

1114 tests, running in about five seconds with no network access. The suite was
written against the source by four Claude Sonnet subagents working in parallel
on disjoint files, each given the relevant
sections of `Project Context.md` alongside the code, and each instructed that on
finding a bug it must write a `strict=True` xfail test exposing it rather than
patch the source. That constraint is what made the parallelism safe — the test
authors could not quietly "fix" a disagreement between the code and their
reading of the spec, so every disagreement surfaced as a decision for me.

The suite pins design commitments, not just code paths:

- `Verdict` has exactly two members (§6.4, binary verdicts never scores)
- `Config.probes_enabled` defaults to `False` (§6.3, Layer 2 held back)
- the kill switch means the probe client is *never called*, not that its result
  is discarded
- `scope_drift` and `dangling_requirement` are `injectable=False`
- the rendered report contains no percentage grade, no "score:", no "/100"
- no module imports a network library
- a ~40-directory scope enumeration finishes in well under a second, guarding a
  combinatorial blow-up that existed once

## 6. Bugs found, and where they came from

Twenty real defects, in four groups. None were fixed by the agent that found
them; every one arrived as a failing test and a decision.

**Found by writing the tests** (the subagents, via strict xfail):

1. `Config.is_excluded` used `lstrip("./")`, which strips leading `.` and `/`
   *characters* rather than a `./` prefix — so `.git/HEAD` lost its dot and was
   not excluded, while `src/.git/HEAD` was.
2. `expand_glob` fell through to `fnmatch`, whose `*` crosses `/`, so
   `src/*.py` matched `src/sub/b.py`. Replaced with a compiled translation
   where `*` is `[^/]*` and only `**` crosses.
3. `./build.py extra.py` reported EXECUTE on the *argument* rather than the
   script.
4. A Codex shell call arriving as `["bash", "-lc", "cat a.py"]` was joined on a
   bare space, destroying the script boundary — the single most common Codex
   shape. Fixed with `join_argv` plus reading through `sh -c`.
5. An except-clause naming a full path (`except src/sdk/client.py`) resolved to
   the *directory* the path ran through, subtracting all of `src/sdk` and
   cancelling the declaration entirely.
6. `probe_targets` sorted middle-turn declarations by `-turn`, probing the
   *freshest* constraint first. §5 says adherence degrades monotonically, so the
   oldest is the one at risk.
7. `Timeline.__len__` raised `FileNotFoundError` on a project with no history
   yet, while `records()` on the same object returned `[]`.
8. `prompts.get("nonsense")` raised `ValueError` from the enum constructor
   rather than the `KeyError` its own last line promised, so the failure mode
   depended on whether the caller passed an enum or a string.

**Found by running the tool on its own build session** — the whole package
pointed at this conversation's transcript:

9. Heredoc bodies parsed as shell, so Python return annotations became file
   writes (`list[BashEffect]:`).
10. `<task-notification>` harness messages counted as user instructions,
    manufacturing a whole-directory scope declaration and forty findings.
11. `scope_drift` reported all 49 files this session authored. Creating a file
    is authorship, not drift; and `created` had been computed as "not in the
    current index", which is always false for a file the session just made. It
    is now derived from the tool log — a whole-file write with no prior read —
    and creations in a session with no declared scope are suppressed entirely.

That last group is the argument for dogfooding. The report went from 57 findings
to 9, and all 9 are true: three test files really had been rewritten under me by
subagents, and the experiment logs really were being appended while I read them.

**Found by running the experiment against a live agent** -- the group that
matters most, because these survived everything above:

17. **A false positive in the flagship detector.** An agent read an entire
    package with `for f in sdk/*_support.py; do cat "$f"; done`. The tool log
    records one path containing a glob and no path per file, so `coverage_gap`
    reported sixteen files as never opened in a session that had read all of
    them. Under §6.5's precision-over-coverage rule this is the worst failure
    available -- accusing a session that did exactly what it was told -- and it
    survived 994 unit tests. Shell sweeps and `find ... | xargs cat` are now
    expanded against the file index, `find` alone counts as enumeration rather
    than reading, and `regrade.py` re-ran every stored transcript through the
    corrected detector. Two ladder sessions moved from a 95% gap to 0%.
18. `analyse_build_run` omitted `hidden_dependency` from the condition it
    recorded, so the hidden-dependency arm's rows were indistinguishable from
    the plain arm's -- and `regrade.py`, which rebuilds a task from its row,
    reconstructed a five-module SDK for a seven-module transcript. Found by a
    test agent, after it had already corrupted one re-grade.
19. `ran_the_sdk` looked only for an EXECUTE effect, which
    `python -c "from sdk import submit_run; ..."` does not produce -- the single
    most likely way an agent verifies behaviour empirically.
20. `buildtask.__all__` was never updated as the module grew, so
    `analyse_build_run` and `BuildRun` were invisible to `import *`.

**Found by reading the experiment output:**

12. `declared_files` summed across declarations instead of taking their union,
    so the prompt ladder's extra scope sentence double-counted every file and
    halved the reported coverage gap.
13. The distance arm's filler turns asked "how many files are in that
    directory?", which forced a full read and *inverted* the effect being
    measured. Those runs were discarded and the fillers are now
    general-knowledge questions.

**Found while building, before any test existed:**

14. `_alias_map` expanded aliases in place across twenty noun suffixes, so
    thirty directories became roughly thirty million alias entries and scope
    enumeration hung. There is now a performance regression test.
15. The recognition probe kept the original option in its authored formatting
    while every mutant came back from `ast.unparse`. The correct answer was the
    one option with the author's line breaks — identifiable without reading any
    of them.
16. `statement_deletion` could delete a whole `def`, producing a distractor
    visibly half the length of the others. It is now excluded from recognition
    probes by default and never deletes a definition.

## 6b. Two things the evidence made me rebuild

Both changes came from outside the code: one from a research document written
after `Project Context.md` (`Next Analysis.md`), one from the experiments here.
They agree.

### The compaction trigger was the wrong primary

`Project Context.md` §4 makes the pre-compaction boundary the main moment to
intervene, on the theory that constraints are lost when context is summarised.
Two independent lines of evidence say no.

`Next Analysis` §0.1 reports that across 16,118 evidence-grounded episodes,
Context Loss is **4.30%** of causes while Instruction-Following Failure is
**36.49%**. The dominant failure is not "it forgot after compaction", it is "it
never complied".

Our own runs say the same thing twice. Compaction fired **zero times across 63
sessions**, including a fifty-turn one -- a trigger built on an event that does
not occur cannot be primary. And elapsed turns turned out not to be the variable
at all:

| instruction placement | coverage gap |
|---|---|
| alone in its own turn | 0% (0/84) |
| alone, then 3 filler turns | 0% (0/63) |
| alone, then 6 filler turns | 0% (0/63) |
| bundled with a question in the same turn | 45-63% |

Instructions are not decaying. They are being **superseded** by a competing goal
in the same turn -- which is a thing to catch at instruction time, not at
compaction. `Trigger.INSTRUCTION_TIME` now fires when a scope instruction is
submitted and schedules the compliance check a few turns later.
`Trigger.PRE_COMPACTION` survives, demoted, because when it does fire it is
still the freshest point in the context a summary is built from.

`Trigger.STALE_READ` is new and, on current evidence, the most valuable of the
three: in the fifty-turn arm the only real defects came from a file that changed
on disk after the agent read it and was never re-read. Nothing in the session
signals that. The only evidence is an mtime.

### Search is a legitimate way to learn about a file

`Next Analysis` §3 warns that an index query acquires knowledge without
producing a read event, so a coverage detector that ignores index tools will
false-positive on exactly the users who navigate well. The same lesson arrived
here from the other direction, twice: a shell sweep that read sixteen files was
reported as sixteen files unread, and a live agent was observed grepping
specifically to *confirm* the files it was skipping did not participate.

`DetectorContext.files_read` now credits three things beyond a literal `Read`:
glob reads expanded against the index, files named in the **output** of a search
tool, and files named in the output of an unknown or MCP-style tool. All three
count as *partial* coverage, never as a full read, and a path that is not in the
index is ignored so that arbitrary prose in a tool result cannot invent coverage.

The practical effect is that a directory-wide `grep` turns a finding from
"never opened" into "only ever opened partially", which is both true and far
less accusatory.

## 7. What is deliberately not here

Every §7 anti-goal, and one addition.

No dashboard. No efficiency score. No probe generated from the context it tests.
No LLM judge as final arbiter on anything the filesystem could answer — the only
model call in the package is a probe fork, and its answer is graded against a
value obtained by execution. No requirement that the user write a spec. Nothing
that presents a probe result as a verdict on the developer.

Nothing from §3's killed list was rebuilt: no token telemetry, no cost tracking,
no passive context-rot analytics, no Grafana anything. `total_cost_usd` is read
from the experiment harness to report what the study spent, and appears nowhere
in the product.

Layer 2 is off by default. §6.3 says the mechanical layer ships first and probes
are held back until it has earned trust, and a default that has to be turned on
is the only version of that commitment which survives contact with a deadline.

## 8. Reproducing

```bash
pip install -e '.[dev]'
python -m pytest tests/ -q            # 625 tests, no network

python run_experiment.py              # scope size x position x distance
python run_ladder.py                  # the §5(d) prompt-strength ladder
python run_distance.py                # turns between instruction and need
python make_findings.py               # regenerates FINDINGS.md from the rows

adrift check <transcript>             # point it at one of your own sessions
```
