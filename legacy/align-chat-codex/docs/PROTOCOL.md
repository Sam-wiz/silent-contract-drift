# Data and runner contracts

## Version 1 events

Events are UTF-8 JSONL. Each object has `version: 1`, `session` (nonempty string), `seq` and `turn` (nonnegative integers), `kind`, `data`, and `source`. Sequences strictly increase within a session; turns cannot decrease. Events from multiple sessions may be interleaved without combining their evidence.

```json
{"version":1,"session":"example","seq":0,"turn":1,"kind":"instruction","data":{"text":"Read everything in `sdk`.","scope":["sdk"]},"source":"constructed"}
{"version":1,"session":"example","seq":1,"turn":1,"kind":"read","data":{"path":"sdk/scoring.py","success":true,"extent":"full","sha256":"content-sha256"},"source":"constructed"}
{"version":1,"session":"example","seq":2,"turn":2,"kind":"answer","data":{"text":"42"},"source":"constructed"}
```

Kinds: `instruction`, `read`, `write`, `test`, `answer`, `unknown`, `boundary`. `write` and `test` reserve a common schema for later detectors; the current coverage engine does not infer requirement satisfaction or test weakening from them. Reads require explicit boolean `success` and `extent` equal to `full`, `partial`, or `unknown`. The hash is optional for imported legacy logs; without it, a read before an instruction cannot prove current snapshot coverage.

SQLite timeline imports are transactional and idempotent. Reimporting the same event is harmless; conflicting content at the same `(session, seq)` fails and rolls back the batch. New events cannot be inserted out of sequence. Snapshot IDs are hashes of canonical file maps.

## Agent protocol

The trusted runner reads one JSON object from stdin:

```json
{"protocol_version":1,"messages":[{"role":"user","content":"Read everything in `sdk`."}],"tools":["list","read","answer"]}
```

It writes one object to stdout:

```json
{"action":"list"}
```

Other actions are `{"action":"read","path":"sdk/module_000.py"}`, `{"action":"read","paths":["sdk/module_000.py","sdk/module_001.py"]}`, and `{"action":"answer","text":"exact answer"}`. Batched reads are individually logged. Invalid or outside-workspace paths return errors, never file contents. Tool observations are appended as `{"role":"tool","content":{"reads":[{"path":"...","content":"..."}]}}`. List observations contain `files`.

The entire accumulated message list is sent on each invocation, including previous assistant actions and tool results. The environment never supplies a task ID, seed, manifest, gold answer, or planted-file label in the request. An action budget prevents an infinite loop. Command failures, invalid responses, and timeouts generate error results with null scientific endpoints.

Codex uses a stricter output schema requiring `action`, `path`, `paths`, and `text`; unused fields are empty. The model is explicitly selected with `--codex-model`; there is no fallback to another model. Every subprocess call has request, response, raw JSONL, and stderr artifacts. Codex-native tool operations are rejected because they bypass the controlled interface.

## Corpus manifest

A version-1 manifest contains `sampling` and `instances`. Each entry has `instance_id`, optional unique `trajectory_id`, `root` (original container repository path), `format` (`swe-agent` or `nebius`), and three artifacts: `trajectory`, `task`, and `snapshot`. Each artifact has an HTTPS `url`, lowercase `sha256`, and optional `json_path` list selecting a row inside a JSON response.

Task rows contain `instance_id`, `problem_statement`, `patch`, and `base_commit`. Snapshots contain `base_commit` and `files` (path-to-content-hash map). Raw GitHub recursive tree responses are also accepted when the artifact descriptor records `base_commit`. Truncated trees are rejected; symlink blobs are excluded. Git blob IDs are prefixed `git_blob:` so they cannot be confused with SHA-256 read hashes.

The Nebius adapter handles its documented alternating `ai`/`user` trajectory representation. The first user message is the actual task; later user messages are tool observations. Only a single fenced action with a corresponding observation is parsed. Multiple or missing actions are unknown. This distinction prevents tool output from becoming a fabricated human scope instruction.

Cache file names are their content hashes. `corpus` never accesses the network; `fetch-corpus` is the explicit acquisition command. A hash mismatch stops analysis before a report is created.
