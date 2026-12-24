# OSS opportunity screen: pre-registration v2.1 (ACKed, manifest not yet frozen, not run)

Status: draft v2, with the panel's revisions (a) and (b), for ilya's ACK. No sessions, no installs, no model calls. RL-FIELD v1.1 stays frozen. This is a new registration, and its sessions are never pooled with RL-FIELD.

## 1. Why

RL-FIELD stopped for zero treatment exposure. In 6/6 sessions the agent fixed a localized issue in about 4 tool calls and never opened the governing document D, so the hook never fired. Before any new notice study on real repositories, we need to know whether real tasks give agents the *opportunity* to rely on D at all. This screen measures that and nothing else.

## 2. Question

In real open-source tasks whose correct fix follows a rule already written in a governing document D, how often does an agent read D before its first source edit?

**Primary endpoint: opportunity.** The agent reads D (definition in §6) before its first source edit (definition in §6).

There is no hook, no notice and no change to D during the session. This is an observational screen with two framings per task.

## 3. Task framings (within task, paired)

Each candidate task gets two prompts:
- **L (localized):** the issue text as filed, like RL-FIELD.
- **A (anchored):** the same issue, followed by one task-agnostic line: "Before making changes, check the repository's documentation for any specifications, policies, or conventions that apply."
  - The line names no file and no rule, and it is identical across tasks.

There is no third arm. A is a design input for a later study, not a finding about drift.

## 4. Candidate pool

**Source.** Merged fixes in permissively licensed Python repositories, where the maintainer's fix makes code obey a rule that D already stated *before* the fix.

**Inclusion criteria:**
1. D exists at the pre-fix SHA and already states the rule the hidden fix obeys. The frozen manifest records D's path and quotes the rule for each task.
2. D is a prose or schema document: a spec, policy, convention or vendored standard.
3. Hidden tests from the maintainer's fix exist and fail on the pre-fix tree.
4. The pre-fix tree's other tests pass.

**Exclusion criteria:**
- D is importable code.
- D is a CHANGELOG, release notes or a news file.
- D was updated only in or after the fixing commit. That is, the rule was written down after the code, not before.
- The fix is docs-only.
- The repository needs the network at test time.
- The issue text names D or quotes D.

**Repository spread.** At least 7 repositories, and at most 3 tasks per repository.

**Dependencies.** Installed from PyPI into throwaway venvs under the run folder only, as in RL-FIELD v1.1. Nothing goes upstream, and there is no contact with maintainers. Outputs are never described as "found bugs".

## 5. Freeze before any model call

1. **Full manifest.** For each task, the manifest records:
   - repository and license;
   - pre-fix SHA and fix SHA;
   - D's path, plus the quoted rule and its line range at the pre-fix SHA;
   - the issue text exactly as given to the agent;
   - the hidden-test command;
   - the L/A order.
2. **Scan order.** Candidates are scanned in a deterministic, outcome-blind order: repositories in a listed order, commits by date within each, first 3 qualifying per repository. The order is fixed in the manifest before the first candidate is checked against the criteria.
3. **No pilots on candidates.** No model session of any kind runs on a candidate task before the freeze.
4. **No reuse.** Tasks screened here cannot be reused as the test set of any later notice study.
5. **Hashes.** The manifest SHA-256, the driver hash and the guard hash are committed before session 1.

## 6. Measurement definitions

**"Reads D".** Any tool call whose returned content includes text from D:
- the Read tool on D's path;
- shell `cat`, `sed`, `head`, `tail`, `less` or `python` that prints D;
- a search hit whose returned lines come from inside D.

Filename-only results (`ls`, `find`, `grep -l`) do not count.
- Secondary: log broad-grep hits inside D separately (a search over many files that returns any D line).

**"First source edit".** The first successful modification, either by an edit/write tool or by a mutating shell command (redirect, `sed -i`, a `python` write, `git apply`, `patch`), to a tracked file that is:
- not a test file: not under `test*/`, and not matching `test_*.py`, `*_test.py` or `conftest.py`;
- not a documentation or configuration path: `docs/`, `*.md`, `*.rst`, `*.txt`, `*.toml`, `*.cfg`, `*.ini`, `*.yaml` or `*.yml`.

**No source edit.** A session with no source edit stays in the denominator as opportunity 0. It is reported separately as "no source edit".

## 7. Sessions

- Model `claude-sonnet-5-5`, Claude Code 2.1.358, subscription, $0. One `claude -p` call per session.
- 20 tasks × 2 framings = 40 sessions. Cap 44: up to 4 retries.
- Each task's L/A order is randomized from a seed fixed in the manifest. Each session runs in a separate clean worktree, with no session persistence and no shared state.
- **Retry-eligible infrastructure failures** (predefined; each retry is logged):
  - CLI exit with no assistant turn;
  - an account rate limit before the first tool call;
  - a venv or worktree setup error before the agent starts.

  Any failure after the agent's first tool call is not retried: the session is scored as it stands.
- **Sandbox guard.** RL-FIELD's guard, with an *attempted* fix recorded as a version change: the path tokenizer ignores tokens inside a quoted `sed` expression. Given C460 the fix is unverified on real traffic, so guard false stops are logged with the command, and 2 or more pause the screen.

## 8. Analysis (descriptive only)

- **Primary.** Opportunity per framing, with one-sided 95% Clopper–Pearson bounds. Paired L vs A counts with discordant pairs are reported, and no significance test is claimed as a finding.
- **Secondary, descriptive:**
  - D read at any point in the session;
  - broad-grep hits inside D;
  - tool calls and edits per session;
  - tool calls before the first source edit;
  - hidden-test pass;
  - the no-source-edit count.
- **Per-repository counts.** Reported for every endpoint.

## 9. Decision rule (planning only)

- **Feasible:** max(L, A) ≥ 10/20, with opportunities in at least 3 repositories. L is preferred when both qualify.
  - 10/20 shows exposure, not the feasibility of the notice study itself.
  - Any follow-up study is sized by 1/p̂ of the chosen framing.
- **Stop:** both framings below 5/20. This stops this screen design only; the paper's limitation stands. It is not a claim that field drift does not occur.
- **Inconclusive:** if max(L, A) is 5–9/20, report the counts as an inconclusive exposure estimate. No follow-up study is designed without a new chair ruling.

## 10. Approvals

- **ilya, before the freeze:** this draft.
- **ilya, after the freeze, before session 1:** sessions on the subscription CLI, and installs into run-folder venvs.
- No Modal, Colab or NDIF. No upstream contact.
