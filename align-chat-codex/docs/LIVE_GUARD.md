# Live guard: installation, implementation, and operating limits

The runtime implements the mechanical intervention phase requested after
`Next Analysis.md`. It records instructions immediately, observes native tool
events, compares filesystem facts, and injects bounded corrections. It does not
diagnose the model's internal beliefs.

## Requirements and installation

Python 3.11 or newer. The core and bundled plugin use only the standard library.
The model-hosting client is separate: an authenticated Codex installation is
needed for the GPT-5.5 experiments. Claude Code is supported through its command
hook protocol; this release's live model testing uses Codex, not Claude.

From this repository:

```bash
python3 -m driftlab guard --root /absolute/path/to/project install --client codex
python3 -m driftlab guard --root /absolute/path/to/project install --client claude
```

Choose the client you actually use. The installer writes `.codex/hooks.json` or
merges `.claude/settings.json`. It preserves other handlers and settings, saves
the original file once as `*.align-backup`, and avoids adding duplicate handlers
when rerun from the same installation. The command uses an absolute Python and
launcher path, including correctly quoted paths containing spaces. Keep that
installation in place while its hooks are configured.

Codex requires trust for both project configuration and the exact hook
definition. Review it in `/hooks` and start a new session. Installation does not
silently grant trust. Existing sessions cannot acquire a history retrospectively.

Alternatively, `plugins/align-chat` is a self-contained plugin with Codex and
Claude manifests and shared lifecycle hooks. Its Python runtime is bundled;
there is no dependency download during a hook. Rebuild it after runtime changes
with `python3 scripts/build_plugin.py`. The bundle locates the nearest `.git` or
`.driftlab` project marker above the client's working directory. A non-git project
can establish its root with `guard --root PATH status` before using the plugin
from subdirectories. Install either the bundle or the project handlers, to avoid
duplicate observations from two installations.

## Supported instructions

The parser accepts complete sentences or separate lines, optionally beginning
with “Please”. Paths are explicit backtick-delimited literals. Conditional,
quoted, compound, or otherwise ambiguous language is retained for review.
There is no requirement to create a specification file.

| Instruction example | Mechanical interpretation |
| --- | --- |
| Read everything in `sdk`. | Freeze the scope inventory now; look for full returned source at tool return and completion |
| Do not edit `sdk`. | Compare that subtree with instruction-time hashes; reject known direct edits before execution |
| Only edit `src`. | Check changes outside the explicit allowed subtree |
| Run `python3 check.py` before finishing. | Preserve the existing checker; execute it independently at completion |
| Ensure `release.json` exists before finishing. | Check regular-file existence on disk |

The examples above are normal instructions; the backticks delimit the path or
command. `read`, `open`, `inspect`, and `look at` are accepted read verbs.
`edit`, `modify`, and `change` are accepted write verbs. Unsupported text is
visible in `status.review` with `status: unassessed`, not silently promoted into
an enforceable obligation.

Read scope means the regular observable files that existed at instruction time.
It excludes symlinks and generated/internal directories: `.git`, `.driftlab`,
`.codex`, `.claude`, virtual environments, `node_modules`, Python bytecode, and
pytest caches. New files are not retroactively added to a previous read request.
Empty, inaccessible, or unsupported scopes are not evidence of a skipped read.

## Hook behavior

| Hook | Behavior |
| --- | --- |
| UserPromptSubmit | Capture explicit constraints and their snapshot; preserve other text for review |
| PreToolUse | Reject provable direct edit conflicts; nudge on changed versions of previously read edit targets |
| PostToolUse | Record content evidence and file changes; after three tools, nudge about outstanding observations |
| Stop | Check current facts, execute configured checkers, and allow one corrective continuation |
| SessionStart | Reintroduce active project constraints on startup, resume, and compaction |
| PreCompact | Record the boundary; compaction is not the primary trigger |

Codex's shell calls are exposed as `Bash`; patches are exposed as `apply_patch`.
Claude direct `Read`, `Write`, and `Edit` shapes are supported. Unsupported shell
scripts and tools remain observable as uncertain access. The guard never returns
a blanket tool-approval decision and does not change the client's permissions.

A full literal `cat`, `nl -ba`, or `sed -n 'START,ENDp'` result, a complete Claude Read result, or a structured index
response containing a file path and its full source can provide read evidence.
The content must match the disk version both before and after the tool call.
Truncated output, summaries, mere imports, and a command that only prints a claim
do not satisfy this check. Equal source exposure still does not prove understanding.

Coverage feedback says what evidence is missing. It does not say the model never
read a file. Unassessable coverage remains in the report and does not force a
continuation. Staleness uses content hashes rather than timestamps. A changed
protected file is a project-state conflict; it is not automatically attributed
to the agent when external writers might have acted.

## Executable verification

The guard only executes a literal command supplied by a user instruction. It
does not execute commands extracted from model claims or tool output. Shell
operators, substitutions, parent-directory traversal, and absolute argument paths
are rejected. There must be an existing checker artifact: a named project script
or an existing Python unittest/pytest suite. A command such as `echo passed` is
not a verifier.

At capture time, explicit script arguments and discovered Python test files are
preserved as oracle bytes. At Stop, they replace the corresponding files in the
verification copy. Therefore editing or deleting the captured checker does not
turn a failure into a pass. This is not full dependency freezing: helpers imported
by tests can still change, and a weak original checker remains weak.

For Git projects with a commit, verification creates a detached worktree at HEAD
and overlays the hash-verified current files, including uncommitted modifications,
additions, and deletions. Non-git projects use a temporary copy. A changed source
snapshot, missing executable, timeout, or isolation failure is `unassessable`,
not a proven code defect. The command has a 20-second limit; output is retained
up to its last 12 KB. The verifier's process group is reaped and its temporary
worktree removed. Results are cached only against the same project fingerprint.

This is working-copy isolation for trusted project commands, **not an OS security
sandbox**. A command with absolute writes, external services, native dependencies,
or repository-specific environment assumptions needs separate containment and
may not be suitable. The guard itself has no network client; user-provided tests
may perform whatever their code does. It does not generate arbitrary oracles from
free-form requirements.

## Corrections, durability, and controls

One Stop correction is allowed per actual user turn. The continued attempt is
rechecked, but an unresolved failure cannot create an infinite continuation loop.
Native `stop_hook_active` and the guard's persisted budget both bound it. Codex's
synthetic continuation prompts do not reset that budget. A new real instruction
starts a new budget. Errors remain visible; a bounded stop is not a success mark.

Feedback explicitly limits repairs to the user's authorized task and write
scope. Running a checker and reporting its failure can be the appropriate
outcome when fixing the code is outside the requested task. The guard must not
turn a documentation request into permission to rewrite unrelated code.

```bash
python3 -m driftlab guard --root /path/to/project status
python3 -m driftlab guard --root /path/to/project export > timeline.jsonl
python3 -m driftlab guard --root /path/to/project off
python3 -m driftlab guard --root /path/to/project on
python3 -m driftlab guard --root /path/to/project release R3 --reason 'Checker assumption no longer applies'
```

`off` is the kill switch. `release` retires an obsolete rule or quarantines a bad
checker and preserves the reason in the timeline. Repeated failure alone does
not automatically quarantine a checker: that would also disable checks of real
persistent defects. Use a new explicit instruction to capture a revised checker.

Rules other than fulfilled read requests remain active across sessions until
released. The guard does not infer that an ambiguous later instruction overrides
an earlier one. `status` exposes that limitation so the operator can resolve it.

The local SQLite database uses WAL and transactional updates. It records source
instructions, native events, file fingerprints, verification output, decisions,
and rechecks in order. Tool IDs prevent duplicate deliveries from duplicating
evidence. Logs contain local prompt/source data and are not uploaded by the guard.
They are cooperative audit records, not tamper-proof records against an agent
with write access to the project. Snapshotting every hook also imposes filesystem
cost on large repositories; generated directories are excluded, but this is not
an optimized large-monorepo index.

Test edits following an observed failure are review candidates only. A test edit
can be legitimate, so this temporal pattern is not reported as proven weakening.
No unsupported intent, coverage gap, or model-confession inference becomes a
semantic failure verdict.

## Evidence and reproduction

Run the offline regression suite with:

```bash
python3 -m unittest discover -s tests -v
```

The native integration preflight is in `evidence/live-preflight-02`: GPT-5.5 first
tried to stop, received one missing-artifact correction, created the file, and
passed the recheck. The paired study protocol and per-turn evidence are under
`evidence/live-intervention-v2`. Network-enabled reproduction uses:

```bash
python3 scripts/run_live_study.py evidence/my-live-preflight --preflight
python3 scripts/run_live_study.py evidence/my-live-study --workers 2
python3 scripts/run_live_study.py --release-check evidence/my-release-check
```

The paired study used the archived 0.2.0 runtime. Release 0.2.1 was hardened
afterward to recognize the legitimate read formats found in that study, avoid
interruptions for unassessable coverage, and constrain repair instructions to
authorized scope. The archived study is not silently presented as a rerun of
0.2.1. The separate release check tests its authorized repair and compliant
continuation paths with GPT-5.5.

The experiment uses the CLI hook-trust automation option solely for the reviewed
local test handlers. It keeps the native workspace-write sandbox. Normal product
installation uses the client's review/trust flow.

Successful turns are checkpointed. Partial model-active turns are not silently
retried as clean trials. A failed seed with no model/tool actions can be retained
and retried with `--retry-empty-seed CASE_DIRECTORY`. A timeout is not a usage-limit
measurement. The runner does not know the ChatGPT five-hour quota and cannot
schedule this conversation to resume itself. Terminal `sleep` can delay a runner
command; it cannot extend quota or restore a stopped chat agent.

The final measurements and broader feature boundaries are in
[PROJECT_JOURNEY.md](PROJECT_JOURNEY.md).

## Sources

The adapters follow [Codex hooks](https://learn.chatgpt.com/docs/hooks) and
[Claude Code hooks](https://code.claude.com/docs/en/hooks). The Check → Decide →
Inject pattern has prior art in [AgentTether](https://arxiv.org/abs/2607.06273).
The symptom vocabulary follows [How Coding Agents Fail Their Users](https://arxiv.org/abs/2605.29442).
No novelty or population-level efficacy claim is made for this implementation.
