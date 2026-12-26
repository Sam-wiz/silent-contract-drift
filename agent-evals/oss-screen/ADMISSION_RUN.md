# OSS screen: §5 admission run record (AMENDMENT_01)

Written 2026-12-25, after Samrudh's install approval in the main chat and before any admission command ran. It fixes how SCAN_PROTOCOL §5 is carried out. It does not change §5's two checks.

## Inputs
- Manifest: `data/manifest_pre_admission.json`, sha256 `961e8e6ca582cc8bc23f7a3bc58436b2ef2b1621d3d9cb48b47b011e9b205f0f`, 14 tasks.
- For every task, `parent_sha` is the fix commit's first parent (checked).
- Driver: `tools/oss_admit_am01.py`.

## Environment
- Run folder: `~/drift-evals/oss-screen/admission-am01/`. Worktrees, venvs, the uv cache and logs all live there.
- One git worktree per task, at `parent_sha`. Worktrees keep git metadata, which hatch-vcs and setuptools_scm need.
- One venv per task, on uv-managed CPython 3.12.15. That meets every task's `requires-python` (the highest floor is 3.11).
- Each package is installed editable from its worktree, together with the test dependencies it declares at `parent_sha`. Everything comes from PyPI, with no upstream CI scripts, tox or nox.

## Dependency sets, by declared source

| Repo | Source |
|---|---|
| attrs, black, click | dependency group `tests` |
| platformdirs | dependency group `test` |
| isort | dependency group `dev`, the only declared test environment |
| markdown-it-py | optional extra `testing` |
| python-dotenv | `requirements.txt` |
| python-tabulate | `pytest`, from tox's default `[testenv]` |
| sqlparse | `pytest`; no test group is declared |

`include-group` entries are expanded. Environment markers are passed through unchanged. Each venv's `uv pip freeze` is saved.

## Checks, run in this order with the manifest's own test command
- **(b) Parent passes.** The worktree at `parent_sha` is left unchanged. Admission needs pytest exit 0.
- **(a) Hidden tests fail on the parent.** `hidden_test_files` are checked out from `fix_sha` onto the parent tree.
  - Pytest exit 1 (tests failed) satisfies (a).
  - Exit 2 also satisfies (a) if the output shows a collection error in a hidden-test file. That case is flagged `collection`.
  - Any other exit code fails (a).
- **Admitted** means (a) and (b) both hold.
- **(c) Diagnostic only: the fix tree passes.** The worktree moves to `fix_sha` and the same command runs. (c) is not an admission criterion.
  - A task that passes (a) and (b) but fails (c) is flagged `oracle-env` and sent to ilya for a ruling.
  - Its admission label is not changed here.

## No in-run fixes
- Nothing is added, pinned or retried during the run: no extra dependencies, no pins, no reruns.
- If an install fails, or (b) fails because of the environment (for example an import error for a third-party module), the task is recorded with its log and reported. Any environment change after that is a separate amendment, reviewed by ilya before it runs.
- Each command times out after 900 s.
- The §5 rule that a failing task is replaced by the next qualifying candidate cannot apply here. All 460 issue-linked rows were screened, so none remain.

## Outputs
- `data/admission_am01.json`: per-task results for (b), (a) and (c), with exit codes, pytest summary lines, flags and the admission label.
- Full logs and freezes stay in the run folder.
- Then the AMENDMENT_01 §4 go rule: at least 10 admitted tasks from at least 5 repositories.
