# Analysis: the merged implementation

Built 2026-09-21 by taking `align-chat-claude` (the `adrift` package) as the
base and porting the pieces `align-chat-codex` (`driftlab`) does better. The
per-implementation verdicts are in `../ANALYSIS.md`; this file
covers what the merge adds, what was tested, and where the hypothesis stands.

## What was taken from each, and why

| Piece | Source | Why it won |
|---|---|---|
| Detector suite (coverage gap, staleness, test weakening, scope drift, dangling requirement) | claude | Five detectors vs. one; the live-verified glob/grep handling is here, not in driftlab's coverage pass |
| Experiment harness + arms (ladder, distance, isolation, build, hidden-dependency, 50-turn drift) | claude | The only implementation that found the real signal (stale belief) and the bundling confound |
| `decide()` interval gate | claude | driftlab applied the 30%/3% gate narratively; adrift encodes it on Wilson intervals |
| Paired-probe layer (mutation recognition, execution, quarantine) | claude | Only implementation of Layer 2; still off by default, correctly |
| Live guard: hooks, constraint grammar, isolated verification, bounded correction, kill switch, release | codex | The only enforcement mechanism in either repo. `adrift inject` prints a correction; the guard *acts* on it |
| Hash-pinned instruction-time baselines | codex | adrift's staleness detector reads mtime; the guard's content hashes are strictly stronger evidence |
| `unassessable` ≠ `missing` distinction | codex | driftlab survived its own false-intervention incident by making "we can't tell" a first-class state; ported verbatim |
| Codex driver for the harness | new (`CodexExecAgent`) | claude's harness only drove `claude`. `codex exec`/`resume` makes every constructed arm cross-model |
| Evidence pinning on run rows | new (`transcript_sha256`, `workspace_sha256`) | driftlab hash-pinned everything; adrift pinned nothing. Now every graded row names the bytes it was graded from |

Deliberately left behind: driftlab's virtual-action harness (`experiment.py`,
`pilot.py`, `native_study.py`, `codex_runner.py`) — superseded by adrift's
harness plus `CodexExecAgent`, which drives the real CLI rather than a
simulated action space; its corpus downloader (Nebius-manifest-specific;
adrift's `measure` covers the analysis side); its plugin bundle (packaging,
not logic); and its SQLite timeline as a *second* store — the guard keeps its
own `live.sqlite` because hook concurrency needs transactions, while the
offline timeline stays JSONL append-only.

## What was tested

- **1,254 tests pass** (`pytest tests/`, ~14s, no network): adrift's 1,204
  plus 38 ported guard tests plus 4 new driver tests, plus net new coverage.
- **38 ported guard tests** cover the driftlab behaviours that mattered:
  instruction-grammar precision (quoted/conditional text goes to review, not
  rules), hash-based staleness, read-content certification (truncated output
  doesn't count, `echo` doesn't count, MCP index results count only when the
  full source is returned), protected-path pre-execution denial, isolated
  checker execution with frozen oracle bytes (a rewritten checker cannot
  manufacture a pass), bounded Stop correction, concurrent-hook history,
  kill switch, install idempotence preserving foreign hooks.
- **4 new tests** pin the merge additions: `codex exec` → `resume` argv shape
  and thread continuity against a stub binary, no-`thread_id` fails loudly,
  and both evidence hashes land on graded rows.
- **End-to-end guard run** (real subprocess hooks, not mocks):
  `UserPromptSubmit` captured `read` + `protect` rules → a `Write` into the
  protected dir was **denied pre-execution** → a real `cat` satisfied
  coverage → `Stop` passed clean.
- **`make_findings.py` regenerates `FINDINGS.md` byte-identical** to the
  claude repo's from the shipped `experiments_out/` rows — the merged repo
  carries the original evidence forward unchanged.

## Does the merge change the hypothesis verdict?

No — and it shouldn't. The merged artifact doesn't add data; it changes what
the project can *do* next.

The empirical conclusion stands as the two repos found it independently:

- **"Agents skip instructed files" is real** (coverage gaps to 93%) but
  **harm was not demonstrated** on the read→answer path (Sonnet 0/41 skips,
  21/21 correct builds; GPT-5.5 0/16, 16/16 × 306 hidden checks).
- The failure that *did* reproduce is **stale belief** — read once, world
  moved, never re-read — which is a *live* problem, invisible to offline
  transcript analysis after the fact.

That is exactly where the merge pays off: the claude experiments identified
the failure mode, and the codex guard is the mechanism that can act on it
mid-session (`file changed since your last read` is a shipped hook behaviour,
tested at `test_staleness_uses_hash_not_mtime`). Separately, each repo had
half the product; the merge puts the measurement that found the wedge and the
actuator that exploits it in one package.

## Honest limits

- `CodexExecAgent` is tested against a **stub binary**, not the real `codex`
  CLI — argv shape, resumption, and rollout parsing are pinned; live behaviour
  against Codex's actual rollout format needs one real run before trusting it.
- The guard's paired-fork evidence (4/4 vs 2/4 corrections) remains a
  mechanism demo, not an efficacy estimate — n=4 pairs with a disclosed
  directive-strength confound.
- `workspace_sha256` pins the post-run workspace (including agent writes);
  it proves what the detector saw, not the pre-run task bytes. Transcript
  pinning is the durable check.
- The probe layer remains unvalidated by construction — off by default, as
  designed.
