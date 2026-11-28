# NEXT ANALYSIS

Companion to `PROJECT_CONTEXT.md`. That file holds the product decisions. This one
holds the evidence base, every link found so far, and an explicit list of what has
**not** been checked yet.

**Read `PROJECT_CONTEXT.md` first.** Then read §0 of this file, because three
decisions in that document are now wrong and §0 says which.

**Link hygiene.** Links marked ✅ were fetched or returned by search and are known
good. Entries marked 🔎 are name-only — the paper or tool is real and was
referenced in a source, but the URL was never confirmed. **Do not guess a URL for
a 🔎 entry. Search for it by name.** If a link 404s, search the title; arXiv IDs
in this space get versioned and mirrored across `/abs/`, `/pdf/`, `/html/`.

---

## §0. Corrections to PROJECT_CONTEXT.md

Three things in the plan are broken by evidence found after it was written.

### 0.1 The compaction-centric trigger design is wrong

`PROJECT_CONTEXT.md` §4 makes the pre-compaction boundary the primary probe
trigger, on the theory that constraints get lost when context is summarized.

Real-session data says otherwise. Across 16,118 evidence-grounded episodes
(arXiv 2605.29442):

| Cause | Share |
|---|---|
| C6 Instruction-Following Failure | **36.49%** (48.50% CLI) |
| C7 Cannot Determine | 26.85% |
| C1 Underspecified Instruction | 15.36% |
| C3 Premature Action | 11.11% |
| C2 Scope Overreach | 9.47% |
| **C4 Context Loss** | **4.30%** |

The agent forgetting across turns is ~4%. Plain non-compliance is ~36%. The
dominant failure is not "it forgot after compaction," it is "it never complied."

**Change:** primary trigger becomes **instruction time** — catch the scope-setting
instruction as it is submitted, enumerate what it covers, check compliance a few
turns later. Compaction boundary demotes to secondary.

### 0.2 Test weakening is not a wedge

At least six benchmarks already cover it, and EvilGenie ships test-file-edit
detection as one of three standard measurement methods. Keep it as a component.
Remove it as the flagship.

### 0.3 The measurement paper is scooped; platform risk is inverted

The characterization paper exists (2605.29442, 20,574 sessions). Do not rewrite it.

But `PROJECT_CONTEXT.md` §8 lists platform risk as "if the labs fix instruction
forgetting, the detector finds nothing." **The data says the opposite.** Overall
misalignment per user turn declines significantly over time, but composition
shifts: Developer Constraint Violation and Inaccurate Self-Reporting **rise** in
share while Wrong Project Diagnosis, Self-Initiated Overreach and Faulty
Implementation fall — significant, and consistent within both IDE and CLI. Code
correctness is being fixed by better models. Constraint adherence and honest
self-reporting are not, because they are harder to reward. **We are on the
growing side of that split.**

New paper target: **the intervention paper**, measured against a number that
already exists — only **2.99%** of resolved misalignment episodes are agent
self-corrected, versus 91.49% requiring explicit developer pushback. The claim
becomes "we raised unassisted self-correction from 3% to N%."

---

## §1. Tier 1 — read completely before writing code

### How Coding Agents Fail Their Users (20,574 real sessions)
arXiv 2605.29442 · Notre Dame / Vanderbilt / Google · May 2026
- ✅ https://arxiv.org/abs/2605.29442
- ✅ https://arxiv.org/pdf/2605.29442
- ✅ Replication package: https://github.com/ND-SaNDwichLAB/coding-agent-misalignment

The single most important source. 20,574 sessions, 1,639 repos, IDE + CLI,
16,118 validated episodes, human-evaluated precision 0.93, LLM-judge accuracy
0.81, inter-rater agreement 0.83.

Symptom distribution:

| Symptom | All | IDE | CLI |
|---|---|---|---|
| S3 Developer Constraint Violation | 38.33 | 32.26 | **49.49** |
| S2 Misread Developer Intent | 26.95 | 28.39 | 24.31 |
| S7 Inaccurate Self-Reporting | 22.58 | 20.36 | 26.66 |
| S5 Faulty Implementation | 17.82 | 22.89 | 8.49 |
| S1 Wrong Project Diagnosis | 11.56 | 12.78 | 9.30 |
| S4 Self-Initiated Overreach | 10.20 | 11.50 | 7.80 |
| S6 Operational Execution Error | 2.87 | 2.09 | 4.32 |

Other numbers that matter:
- 90.50% of episodes cost effort/trust only; 8.44% easily-reversed system damage
- Visible resolution only 9.33%; of those **2.99% agent self-corrected**
- Cross-session persistence: P(misalignment next session) 0.519 vs 0.336 = +54%
- 73.68% of S3 episodes trace to C6 Instruction-Following Failure
- C3 Premature Action is the top cause of S1 at 41.01% ← the `scoring.py` shape

**Why it is also an opportunity, not just a scoop:** their C7 "Cannot Determine"
is 26.85%, reaching 49.50% on S5 and 48.17% on S7 — precisely the symptoms that
depend on hidden project state. The authors state that closing this gap requires
richer data instrumentation such as project state snapshots, and propose running
the pipeline continuously on live sessions. **That is this product, described as
their future work.** Also note the scope limit: they only see misalignment that
surfaced through visible developer pushback. Silent workarounds are invisible to
them and visible to us via the tool log.

**Explore:** clone the replication package. Their extraction / post-validation /
annotation prompts are published in Appendix F — reuse the taxonomy verbatim,
do not invent one. Check whether episode records retain turn indices; if so, the
S3 episodes are a ready-made labelled corpus for the coverage-gap detector.

### From Confident Closing to Silent Failure (false success)
arXiv 2606.09863 · June 2026
- ✅ https://arxiv.org/abs/2606.09863
- ✅ https://arxiv.org/html/2606.09863

9,876 tau2-bench trajectories (8 model families) + 1,879 AppWorld trajectories.

- False success = 45–48% of failures in single-control tau2-bench domains
- **75.8%** of failures among AppWorld self-assessing coding-agent trajectories
- **3%** in dual-control telecom, where an independent user simulator verifies state
- Per-model rates span 13%–89%; Qwen3-Max-Thinking highest at 79% (reasoning ≠ protection)
- **LLM judges fail:** no config across 5 judges × 5 prompt strategies exceeds
  AUROC 0.65 on tau2-bench; 0.54 on AppWorld. Judges use surface proxies
  (confident closing language, action-sequence volume) not verified state.
- **TF-IDF detectors reach AUROC 0.83 / 0.95.**

The 45% → 3% collapse when an independent verifier exists is the strongest
single argument for this product anywhere in the literature. Lead the paper with it.

### Parallel Context Compaction
arXiv 2605.23296 · May 2026
- ✅ https://arxiv.org/abs/2605.23296
- ✅ https://arxiv.org/html/2605.23296v1

Establishes that you cannot know what survived compaction without checking:
context reduced 90–99% in token count, the model decides what to keep with no
guarantee of consistency across runs, prompt instructions about summary volume
largely ignored, and retained information fluctuates run to run. Names Claude
Code and Codex as systems relying on synchronous LLM summarization.

### Training a Misaligned Reward Seeker (Anthropic)
- ✅ https://alignment.anthropic.com/2026/reward-seeker/

Already summarized in `PROJECT_CONTEXT.md` §5. Honeypot inversion, truncate-and-
replay, the sneaky-hacking Goodhart threat, prompt-strength ladder (97.1% → 22.9%).

---

## §2. Tier 2 — architecture and method

### Runtime intervention (closest architectural prior art)
- ✅ AgentTether — Graph-Guided Diagnosis and Runtime Intervention · https://arxiv.org/pdf/2607.06273
  Check → Decide → Inject at two hooks (on tool return, on text response), harness
  around the agent without modifying its policy. **This is our architecture. Cite it.**
- ✅ When Agents go Astray: Course-Correcting SWE Agents with PRMs · https://arxiv.org/pdf/2509.02360
  Supervisor over a coding agent; "Task Specification Violations" category with
  recovery = redirect to original requirements. Published prompts. Steal the schema.
- ✅ From Agent Traces to Trust — survey of evidence tracing & execution provenance · https://arxiv.org/pdf/2606.04990
  Best single map of the guardrail landscape. Start here to find what §4 missed.
- ✅ AgentDoG 1.5 · https://arxiv.org/pdf/2605.29801 — argues for the Pre-Reply hook
  because exposed hooks vary across frameworks. Relevant to tool-agnostic schema.
- ✅ DreamGuard · https://arxiv.org/html/2608.05695
- ✅ ProbGuard · https://arxiv.org/pdf/2508.00500
- ✅ LlamaFirewall · https://arxiv.org/pdf/2505.03574
- ✅ TemporalGuard (SAIV 2026) · https://dl.acm.org/doi/10.1007/978-3-032-32357-6_7
- ✅ HINTBench · https://arxiv.org/pdf/2604.13954 — good bibliography, mine it
- ✅ Survey on Agentic Security · https://arxiv.org/pdf/2510.06445
- ✅ Arthur — guardrails best practices (industry) · https://www.arthur.ai/blog/best-practices-for-building-agents-guardrails
- 🔎 AgentDoG (original) arXiv 2601.18491 · TrajAD 2602.06443 · AgentAuditor 2506.00641 ·
  ToolSafe 2601.10156 — IDs from HINTBench's bibliography, URLs unverified
- 🔎 Task Shield · AgentSpec · Agent-Sentry · ToolEmu · AgentOps — named in the
  provenance survey, no IDs captured

Note: nearly all of this is safety/security, not comprehension. That is why the
space stays open despite the density. Confirm that before assuming a competitor.

### Exploration and localization
- ✅ SWE-Explore-Bench · https://github.com/Qiushao-E/SWE-Explore-Bench
- ✅ SWE-Explore paper · https://www.alphaxiv.org/abs/2606.07297 (arXiv 2606.07297)
- ✅ RepoLaunch (has a "File Localization Failure" category) · https://arxiv.org/pdf/2603.05026
- ✅ Understanding Code Agent Behaviour (Majgaonkar et al.) · https://arxiv.org/pdf/2511.00197
- ✅ FastContext · https://arxiv.org/html/2606.14066v3
- ✅ Exploration Structure for Multi-File Change Localization · https://arxiv.org/html/2606.11976v1
- ✅ Agent trajectories as programs · https://arxiv.org/pdf/2606.16988

Caution: file-level localization is already strong on these benchmarks. This
literature is about single-issue tasks with fresh context, not long sessions with
explicit human scope instructions. Different problem. Do not measure against it.

### Reward hacking / test manipulation
- ✅ EvilGenie · https://arxiv.org/html/2511.21654v2 · https://www.alphaxiv.org/overview/2511.21654
- ✅ EvilGenie code · https://github.com/JonathanGabor/evilgenie_inspect
- ✅ SpecBench · https://arxiv.org/html/2605.21384v1 — excellent related-work section
- ✅ CapCode / Do Coding Agents Deceive Us · https://arxiv.org/pdf/2606.07379
- ✅ ImpossibleBench (ICLR 2026) · https://openreview.net/forum?id=SeO4vyAj7E
- 🔎 TRACE — reward hack detection via contrastive analysis, arXiv 2601.20103
- 🔎 Terminal Wrench (331 hackable tasks, 3,632 exploit trajectories)
- 🔎 RHB (RL post-training: 0.6% → 13.9% exploit rate)
- 🔎 Countdown-Code

**Important nuance.** EvilGenie found LLM judges highly effective on unambiguous
reward hacking, with minimal gain from held-out tests. That does not contradict
2606.09863's AUROC 0.54–0.65. **Trace length is the variable:** judges work on
short traces with unambiguous violations, collapse on long traces and ambiguous
claims (see also 0.070 localization accuracy on long SWE-bench traces vs 0.292 on
short ones). We operate on long sessions, so mechanical-first holds — but state
the boundary explicitly or a reviewer will hand us EvilGenie.

### Completion claims and hallucinated state
- ✅ Push Your Agent (Quantitative Goal Persistence) · https://arxiv.org/pdf/2605.23574
- ✅ Agent-Diff — parameter / outcome / action hallucination taxonomy · https://arxiv.org/pdf/2602.11224
- ✅ Data Leakage Risks in Tool-Using Agents · https://arxiv.org/pdf/2606.17114

### Context, memory, compaction
- ✅ CompactionRL · https://arxiv.org/pdf/2607.05378
- ✅ OCR-Memory · https://arxiv.org/pdf/2604.26622
- ✅ Less Context, Better Agents · https://arxiv.org/pdf/2606.10209
- 🔎 ACON (failure-driven compression guidelines) · LongMemEval · LoCoMo ·
  MemoryBank · LongMem

### Probing methodology
- 🔎 MCT — Mutation-based Consistency Testing (operator replacement, statement
  deletion → mismatched code/description pairs)
- 🔎 SpecEval — counterfactual analysis with semantics-preserving perturbations
  (Def-use Break, If-else Flip, Independent Swap, Name Random, Name Shuffle),
  Progressive Consistency Score
- 🔎 Recognition-vs-recall dissociation in LLM introspection
- 🔎 Kadavath et al., "Language Models (Mostly) Know What They Know"
- 🔎 Song / Hu / Mahowald, "Language Models Fail to Introspect"

**These five are the probe layer's entire methodological foundation and none has
a verified link. Resolve them first.**

### Multi-turn degradation
- 🔎 Laban et al. — LLMs Lost in Multi-Turn Conversation (39% worse, 112% less reliable)
- 🔎 Multi-IF (o1-preview 88% → 71% turn 1 → 3, "instruction forgetting")
- 🔎 EvolIF (~18 reliable turns for 2026 frontier models)
- 🔎 MMPB (reminder strategies failed to fix mid-position forgetting)

### Failure taxonomies — pick one, do not invent
- 🔎 AgentRx (9 categories, first-unrecoverable-step localization)
- 🔎 TRAIL · MAST (Cemri et al., 14 failure modes, 1,642 traces, NeurIPS) ·
  AgentAtlas (adopted AgentRx rather than proposing another) ·
  HiL-Bench ("Completion: the agent never makes the critical tool call")
- 🔎 Zhang et al. 2025, automated failure attribution in multi-agent systems (ICML)

### Adjacent empirical studies (from 2605.29442's bibliography — IDs given there)
- 🔎 SWE-chat, Baumann et al. · arXiv 2604.20779 — **only 44% of agent-written code
  survives into final commits**; 6,000 sessions, 355,000+ tool calls
- 🔎 Programming by Chat, Tang et al. · arXiv 2604.00436 — 11,579 IDE sessions
- 🔎 Where Do AI Coding Agents Fail? · arXiv 2601.15195
- 🔎 Why Are AI-Agent PRs Unmerged? · arXiv 2602.00164
- 🔎 Beyond Resolution Rates · arXiv 2604.02547
- 🔎 Composer 2 technical report (Cursor) · arXiv 2603.24477
- 🔎 Shen et al., bidirectional human-AI alignment · arXiv 2406.09264

### Anthropic alignment lineage (context for the reward-seeker post)
- 🔎 Natural Emergent Misalignment, MacDiarmid et al. · arXiv 2511.18397
- 🔎 Wang et al. 2025 · arXiv 2506.19823
- 🔎 Betley et al., emergent misalignment · arXiv 2502.17424
- 🔎 Carlsmith, Scheming AIs · arXiv 2311.08379

---

## §3. Products, tools, repos

### Greppable (upstream substitute — study the hooks, not the format)
- ✅ https://greppable.ai
- ✅ https://github.com/greppable/spec — 11★, 1 commit, Shell, Mar 2026
- ✅ https://github.com/greppable/greppable-cc-plugin — 3★, 10 commits, Apr 2026, v0.9.6
- ✅ https://github.com/greppable/explorer — 0★, TypeScript, May 2026

Solo project, no public org members. **The reason to read it is the plugin hook
design**, which is four of our planned components already shipped:
SessionStart injects artifact inventory · PreToolUse checks `rules.gdl` and
injects matching rules before file edits · PostToolUse validates via `gdl-lint.sh`
· `/greppable:status` does stale detection · background memory extraction.

None of it verifies anything. It injects knowledge and never checks whether the
agent used it. Their `ARCHITECTURE.md` lists "Stale Schema Read" as a known
failure mode and mitigates it with a *procedural convention*, not a check.

GDLM memory runs active → archive → history with compaction that preserves
originals in `history/`. **That makes compaction fidelity diffable** — rare, and
worth a look as a probe surface.

Their benchmark shape is directly copyable: n8n v2.8.3, 16 GDL files / 19,025
lines, 40 questions across 4 tiers, judged by Sonnet 4.5 → 87.4% vs 76.9%
accuracy, 8.1 vs 14.2 turns, $0.064 vs $0.105 per question.

**Explore:** read `specs/GDLM-SPEC.md` (three-tier memory model) and the
`hooks/` directory of the plugin. Those are the two files that matter.

### Already-shipped things that do pieces of our job
- ✅ **nuhuh** — Stop hook: extracts claims from the agent's final message,
  verifies against reality (runs full test suite in a clean process, reads exit
  code, checks files on disk, hits localhost), zero LLM calls in the verify path.
  Cites 2606.09863. · https://zenn.dev/sjh9714/articles/c2a5bb0f1d4930?locale=en
- ✅ **hoangsa PR #16** — shipped PreToolUse hook on Grep|Glob that counts code
  searches and nudges once past threshold 4; fires once per session via a sentinel
  wiped at SessionStart; **never blocks** ("a nudge, not a gate"). Same architecture
  as their `lesson-guard` and frustration `prompt-guard`.
  · https://github.com/unknown-studio-dev/hoangsa/pull/16
- 🔎 **Mindlas** — closest live competitor. Deterministic gauges under the Claude
  Code prompt, pairs each alert with a correction and measures its effect before
  and after. Infers rot from session metadata; does **not** interrogate the session.
- 🔎 **contextrot** (PyPI) — local transcript analysis, finds the context fill where
  the agent starts degrading

### Memory / index layer (upstream substitutes, and new failure surface)
- ✅ codebase-memory-mcp writeups · https://themenonlab.blog/blog/codebase-memory-mcp-stop-grep-start-graph
  · https://dev.to/arshtechpro/stop-making-your-ai-coding-agent-grep-your-whole-repo-try-codebase-memory-mcp-4g8l
  (~3,400 tokens for 5 structural queries vs ~412,000 grep-and-read)
- ✅ Greplica · https://github.com/autoloops/greplica
- ✅ agentmemory · https://github.com/rohitg00/agentmemory
- ✅ igrep · https://pypi.org/project/igrep-tme/
- ✅ Claude Code memory teardown · https://dev.to/chen_zhang_bac430bc7f6b95/claude-codes-memory-4-layers-of-complexity-still-just-grep-and-a-200-line-cap-2kn9
- 🔎 SocratiCode · Graphify · Superpowers

**The quote to internalize**, from a practitioner who built one: the hard part is
not indexing, it is invalidation, because a stale symbol map is worse than no map
— the agent trusts it completely. They gave up on freshness and put a staleness
warning in the read path instead.

**Consequence, both ways.** Bad: an index query is a legitimate way to acquire
knowledge without a read event, so the coverage detector must count index queries
as reads or it will false-positive on sophisticated users. Good: every memory layer
that ships creates a new detectable failure — the agent operating confidently on a
stale index.

### Dead ground — do not rebuild
Claude Code emits OpenTelemetry natively. claude-code-otel · claude-code-tracer ·
claude-code-monitor · official Grafana dashboard · SigNoz guides · Amazon
CloudWatch Coding Agent Insights. 🔎 all — no dashboard, ever.

---

## §4. Explore — what has NOT been checked

The prior research pass made a "nobody is doing this" claim on three searches and
was wrong twice (AgentTether, SWE-Explore). **Assume the same is true of anything
below until it has been searched properly.** Do not report a gap as open without
at least five distinct query formulations.

### 4.1 Resolve the 🔎 entries
Priority order: the five probing-methodology papers (§2, probe layer has zero
verified foundation) → the four multi-turn degradation papers (they are the
motivation section) → the taxonomies (a reviewer will ask which one we adopted).

### 4.2 Direct prior-art searches not yet run

Each of these could kill or reshape a component. Run them.

- **Instruction coverage / scope compliance.** Has anyone measured whether an
  agent reads files an explicit human instruction covered, as a function of turns
  elapsed? This is the core novelty claim and it has never been searched directly.
  Try: "instruction coverage agent", "scope compliance LLM agent", "directive
  adherence file access", "did the agent read the file".
- **Belief-vs-disk / world-model drift in coding agents.** Try: "agent world model
  code state divergence", "stale belief detection agent", "agent state tracking
  codebase".
- **Claim extraction from agent output.** nuhuh does it in a hook. Is there
  academic work? Try: "claim extraction agent transcript verification",
  "natural language claim to executable assertion".
- **Assertion / test oracle generation from conversational requirements.** The
  whole probe layer depends on this being tractable. Try: "test oracle generation
  natural language requirements LLM", "assertion generation from specification".
- **Requirements traceability with LLMs.** Classic SE field, likely has 20 years
  of relevant work on linking stated requirements to code artifacts.
- **Prompt-caching economics of forked subagents.** Cost model for the probe layer
  rests on cache reuse. Verify empirically, do not assume.
- **`/insights` in Claude Code.** Named in 2605.29442 as an early step toward
  continuous log analysis. Find out exactly what it does — it is the most likely
  first-party absorption vector.
- **Anthropic / OpenAI / Cursor changelogs, last 90 days.** Everything in this file
  is from ≤ Sept 2026 sources. This field publishes monthly.

### 4.3 Bibliographies to mine
`2606.04990` (provenance survey), `2605.21384` (SpecBench related work),
`2604.13954` (HINTBench), and `2605.29442` §2. These four cover most of the
field between them and will surface work no keyword search found.

### 4.4 Standing rule
When a search returns nothing, that is weak evidence. Reformulate with different
vocabulary — the same idea appears as "drift", "misalignment", "spec adherence",
"instruction following", "constraint violation", "goal persistence", and
"provenance" depending on which community wrote it. Check all of them before
concluding anything is unclaimed.

---

## §5. What the evidence says is still open

Stated as claims to be disproved, not as facts:

1. Nobody detects coverage gaps live, from declared scope, on an in-progress
   session with no known outcome. (Existing attribution methods are confined to
   failed trajectories and need fault injection or replays.)
2. Nobody instruments belief-versus-disk during a session.
3. Nobody holds a per-project accumulated constraint history.
4. The group with the best data in the field (2605.29442) names project-state
   instrumentation as the thing blocking 26.85% of their own analysis.

Item 4 is the strongest positioning fact available. Item 1 is the one most likely
to be wrong. Try hardest to disprove item 1.
