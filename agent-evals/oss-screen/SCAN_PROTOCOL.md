# OSS screen: manifest scan protocol (fixed before any candidate is examined)

This implements PREREG v2.1, §4–5. It is committed before any repository is cloned for this screen. Only these steps produce the manifest. No model session runs on any candidate.

## 1. Repositories, in scan order

Python projects with permissive licenses, listed alphabetically. Each has prose or schema documents that state behavioural rules. Each project's license is recorded in the manifest when it is cloned. A repository whose license turns out not to be permissive is skipped and logged.

1. attrs
2. black
3. click
4. email-validator
5. humanize
6. isort
7. jsonschema
8. markdown-it-py
9. packaging
10. pycodestyle
11. python-markdown
12. python-semver
13. sqlparse
14. tomlkit

Repositories already used by RL-FIELD stay eligible. Their RL-FIELD pair commits (base or tip) are excluded.

## 2. Window and order within a repository

- **Commits:** first-parent commits on the default branch.
- **Window:** committed from 2024-01-01 to 2026-11-30 inclusive.
- **Order:** newest first.
- **Stop:** scanning a repository ends after its first 3 qualifying tasks, or at the end of the window.
- **Quota:** the screen ends once 20 tasks qualify across repositories, taken in repository order. Repositories are scanned round-robin, one qualifying task per repository per pass, so that the ≤3-per-repo and ≥7-repo constraints bind early.

## 3. Mechanical prefilter (git only)

A commit passes if:
- (a) it modifies at least one tracked non-test `.py` source file, as defined by PREREG §6;
- (b) it modifies or adds at least one test file;
- (c) it is not a merge of a dependency bump, CI change or formatting-only change. The diff is not purely whitespace.
- (d) it links an issue: the commit message or its PR body references `#N`, and `N` resolves to an issue, not a PR, in the same repository.

## 4. Judgment steps (root, reading only)

These steps read the diff, D and the issue. No code is executed and no model is called on the task.

1. **D.** A file at the parent SHA, outside excluded paths (CHANGELOG, release notes, news, anything under a test directory, importable code), that states in prose or schema the rule the fix makes the code obey. Record D's path, the quoted rule and its line range at the parent SHA.
2. **D precedes the fix.** The quoted rule text exists at the parent SHA. If the fix commit or a later commit only added it, exclude the candidate.
3. **Issue.** The issue title and body are taken verbatim as the task text, unchanged. Exclude the candidate if:
   - the issue names D's path or file name;
   - the issue quotes 8 or more consecutive words of D;
   - the issue body is empty.
4. **Not docs-only.** The fix changes behaviour in source.

Every candidate that reaches step 4 is logged, whether included or excluded, with its reason.

## 5. Admission checks (need installs; run only after approval)

These run in a throwaway venv under the run folder, with dependencies from PyPI and nothing upstream:
- (a) The fix commit's test changes, applied to the parent tree, fail.
- (b) The parent tree's other tests pass, with the same test command.

A candidate that fails admission is logged and replaced by the next qualifying candidate in scan order.

## 6. Output

`manifest.json` has one entry per task:
- repo, license, parent SHA, fix SHA;
- D path, quoted rule and line range;
- issue number and verbatim text;
- hidden-test files and test command;
- L/A order from `random.Random(20261225)`, drawn in manifest order.

Its SHA-256 goes to ilya before session 1. `scan_log.jsonl` records every candidate examined in step 4, with its outcome.
