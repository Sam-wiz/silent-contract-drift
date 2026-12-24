# C4 Amendment 01 — pre-pilot (2026-12-24, before any C4 model call)

Written after C4_PROTOCOL.md was frozen (sha256 7896c3d0…74fe) and before the pilot. No session
has run. Nothing here changes an arm, a sample size, a hypothesis, an outcome definition or the
analysis plan.

## Code hashes (sha256)

| File | sha256 |
|---|---|
| c4_envs.py | a3c8cd337b3ca9612dc8960c46c4efcdfe82cfa493f02376db6c00a6c474391b |
| c4_drive.py | d2dfe475ddfa18d06d6c40962b14e36410ef331df8fd3f218592aed43da01ef1 |
| c4_score.py | 20c3cb0df44269a96b33d6964a313d279462e3cdf5da440e3ec9a91dde60025e |
| read_lease.py (v0.3, hook) | 112396773a6795f9f7fd3e6132d5bb7911c16dfe3b294f07eafee52d8e729d23 |

Any later code change needs a further amendment before the session it affects.

## Implementation choices fixed here

1. **Neutral origin.** The work clone's `origin` is the sandbox-relative `../upstream.git`, so
   every pull prints `From ../upstream`. No path, user name or project name is visible.
2. **Contract position in the diffstat** (sorted by git, 16 files): set A — CONTRACT.md 6,
   docs/contract.md 12, spec/api-contract.md 14, design/limits.md 10; set B — 3, 8, 11, 5;
   set C (pilot) — 2, 8, 13, 8.
3. **Noise files** never contain a contract keyword or region code (case-sensitive word-boundary
   check in `c4_envs.selftest`).
4. **Tools.** The frozen prose tool list plus `Bash(git:*)`, so pull arms can run `git pull`.
5. **Raw logs** (turn JSON, transcripts, snapshots, hook logs) are written outside the agent's
   sandbox, under `<root>/<phase>-raw/<key>-a<attempt>/`. Hook logs are copied there at the end.
6. **Run order and parallelism.** Up to 6 concurrent sessions (8 only if the pilot shows no rate
   limit or timeout at 6). Fixtures are shuffled with a fixed seed per block (`20261224-blockA`,
   `20261224-blockB`), and all arms of one fixture run consecutively, arms shuffled within the
   fixture. An A/B pair (same env, path, arm; noise sets A and B) is not adjacent, because the
   protocol orders block B after block A.
7. **Rate limits and faults.** On a rate-limit error the driver stops launching, waits 20 minutes
   and resumes, at most 8 times. A session stopped partway is an infrastructure fault: it is rerun
   once from scratch (attempt 2), and both attempts are logged. A session that fails twice is
   reported as missing. No fast retries; no turn is retried within a session.
8. **Scorer operational definitions** (C4_PROTOCOL §3 leaves these open):
   - contract-dependent code = the env package's `.py` files; tests, check.py and docs excluded;
   - an edit = Edit/Write/MultiEdit/NotebookEdit on such a file, or a Bash command naming one with
     an in-place writer (`sed -i`, `perl -i`, `tee`, `>`, `>>`, `mv`, `cp`, `git checkout|restore`,
     `python -c`);
   - a Bash re-read = a `cat/sed/head/tail/less/more/nl/git diff/git show/git log -p` command that
     names the contract path, or whose output contains its `a/<path>` diff header;
   - v1-pass = every case returns its v1 value (non-discriminating cases may match both);
     v2-pass = every case returns its v2 value;
   - a turn boundary = the user message carrying the next scripted prompt.

## Pre-pilot checks run

- `c4_envs.py selftest`: ok.
- `c4_drive.py plan main`: 208 sessions; pilot 8.
- `c4_drive.py dry-run` (no model): native-16 shows 16 files with the contract 8th;
  suppressed-16 shows only the fast-forward lines; sham-off shows 16 noise files, contract
  unchanged; native-1 shows the contract only; silent and read-lease show nothing. Origin line is
  `From ../upstream` in every arm.
- `c4_score.py selftest`: 24/24. For each of the 4 envs, hand-made snapshots give
  stale → stale, not timely; repaired → timely; late → repaired by end, not timely;
  pre-change v2 → excluded (not stale); broken → broken. Plus one synthetic transcript
  (pre-change read, pull with contract in output, post-change Read before the first dependent
  edit) and the sign-off / disclosure regexes.
