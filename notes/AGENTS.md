# align-chat-RL: agent instructions and handoff

This file is the handoff for this project, shared by Codex and Claude. Keep it
updated as work progresses. The root `RL/AGENTS.md` only routes here.

## Status: REOPENED for the paper (2026-11-29); clean re-run done 2026-12-01; public, paper complete 2026-12-02; extension (REPORT §15) 2026-12-04

**2026-12-19, training direction (ink-select-1), user-approved, free tier only.**
- **Goal:** teach Inkling 2 Small to check for changed files and repair only when needed.
- **Code:** `agent-evals/finetune/selective/`:
  - `schedules.py`: varied change turns, harmless, two-change and revert sessions, moved contracts;
  - `harness.py`: `file_info` tool, paged reads, per-turn grading, token accounting;
  - `metrics.py`;
  - `sampler.py`: in-session free sampling only;
  - `pipeline.py`.
- **Checks:** the offline `selftest.py` and an 85-session scripted sweep pass.
- **Preregistration:** `agent-evals/finetune/fireworks-training-runs/ink-select-1/PREREG.md` sets out arms, digests and the S1–S4 success criterion, with a 2027-01-02 cut-off. Committed and pushed as 386f83d4 before any model call; Amendment 1 (smoke stage, envs.py error message) is appended.
- **Progress (2026-12-19):** smoke run passed (2 training-split sessions, in-session free sampling, spend unchanged at $1.78). Baselines stage launched. Decision script: `selective/criteria.py` (S1–S4 plus schedule-clustered CIs).
- **Order:** baselines (untrained / prompt-only / guard, which settles the tool question first), then teacher transcripts, then training with 2 seeds.
- **Rules:** every stage goes through fwq, free tier only. Raw transcripts in `selective/results/` stay out of git.
- **Progress (2026-12-22):** baselines, teachers, seed 0 (always, select) and their evals are done. Seed-0 preliminary decision: S1/S2/S3 fail, S4 passes; timely untrained 1/28, prompt 19/28, guard 25/28, always 16/28, select 11/28; select with `tools=none` 0/28. Amendments 2 (s0 sampling outage) and 3 (s1 training-call timeout, close() bug, training-call retries) are in PREREG; aborted runs kept under `selective/results/aborted/`. Seed 1 runs via `~/drift-evals/ink-select-1/chain3.sh` (select, then always), free tier through fwq.
- **Final result (2026-12-22, both seeds):** preregistered decision **FAIL** (S1, S3 fail; S2, S4 pass; `selective/criteria.py`). Timely: untrained 1/28, prompt 19/28, guard 25/28, always-reread 30/56, selective 25/56; check tokens select/always 0.77, select/prompt 1.03. Amendment 4 (always-s1 adapter drop) logged; 0 retried training calls in the four final runs.
- **Post hoc (Amendment 5, written before any post-hoc run):** A in-distribution fit (`indist.py`, done: students 74–91% vs teachers 82%); B always-reread in-distribution retrain; C noticing vs acting (`noticing.py`, reviewer-written, summary in `selective/NOTICING.md`: selective defers in 11/56, mostly seed 0); D ownership line at turn 1 (`posthoc.py`, decision rules in PREREG). B and D run via `~/drift-evals/ink-select-1/chain6.sh` (free tier, fwq), logs `posthoc-{always,select}.log`.
- **Paper (2026-12-23):** pushed 71b14a9e (external-review fix pack) and 629e0733 (strict held-out per-start tests, grader disclosure in main text, protocol-timing wording).
  - Head-study strict primary: dropping the two selection starts leaves 9 starts. T vs R is 6–0 / 7–0 (p 0.031 / 0.016); under the old 3.12 grader it is 5–0 on both (p 0.0625).
  - The POSTHOC-OWN placeholder is removed.
  - Analysis D done (2026-12-23, one seed, post hoc): ownership line converts 5 of 7 noticed-but-late selective sessions (post-hoc rule outcome deferral; all 4 explicit deferrals; timely 15 → 20 of 28, p = 0.125); always-reread N = 2, no verdict (20 → 17); untrained + line 3/28. In paper: the whole training study is now an appendix, as PREREG requires (commit dfc94f06); the main text has only pointers, REPORT §19, run.md; score rows released.
  - Amendment 6 control done (2026-12-23, seed-2 retrain, committed before the run 5ddea450): **not supported**. Of 7 noticed-but-late sessions the line converted 4, placebo 3, second rollout without the line 2 (limit 1.75). Timely 15/13/18/15 of 28. Paper appendix and REPORT §19 updated; the ownership account is now framed as open. Ilya panel reviewed it (5 models); its framing edits are in d4d4486a and it signed off with no further round.
  - The training study is in the appendix per PREREG (dfc94f06; on main since 629e0733). Pranav's `merge-sam` branch (his machine only) merges his paper edits with c429460a (e7c702ab), adds the r6 review fixes, and merges 53ebea18 (r7); it is not pushed yet and needs review before arXiv.
  - Ilya panel review of ecb93c71 (2026-12-23): ready after text and statistics fixes, no new runs. Applied: abstract and bullets scoped, paired tests now exact McNemar (pressure 0.008 / 0.22 / 4e-9 / 0.012; reviewer 29:0, 4e-9; timing forks 11:2 p 0.022, early cue 9:0 p 0.004, naming 4:0 p 0.125), Qwen/Gemma and tool-ablation scope, Devin arm-b n note, Amendment 6 leads the training appendix.
- **Release rc4 (2026-12-24):** main db707ac8, tag v1-arxiv-rc4 → 8b1f174d, tarball sha256 ade87ae5…, 27 pages, README 100 lines. Description and topics are set; no GitHub Release until arXiv.
  - Privacy sweep of the tree and all 35,570 history blobs. No credentials anywhere: the key-shaped strings sit inside encrypted reasoning blobs. The history still holds the username and local path in an old guard sqlite (c87a3deb) and in 25 truncated "tail" fields, which are now fixed in the tree.
  - **User decision (2026-12-24, via ilya): leave history as it is; no rewrite or force-push.** `.gitignore` now blocks new `.adrift/*.sqlite` ledgers, and `tools/scrub.py --check` flags split username fragments.
  - Next: the mentor and Pranav review rc4. Any substantive PR changes mean an rc5 before arXiv.
- **C4 cross-model (AMENDMENT_04, 2026-12-25).** Driver: `agent-evals/drift-v2/c4_xmodel.py` @4697c93d. Run log: `C4X_RUN_LOG.md`. REPORT §24 (numbered §22 in rc11c).
  - **Bridge:** Sonnet 5.5 on read-lease 0.4. B-notice 24/24 timely (CP lower bound 0.883), B-silent 0/16. 0 protocol failures; ilya ACKed the pass. Disclosure 4 covers 3 pre-treatment rate-limit re-runs. The 0.4 notice arrives at SessionStart:resume.
  - **S6 (Sonnet 5.6) and X (Codex):** launched 2026-12-25 03:00 IST at par 2; both finished 64/64 with 0 aborts. Analysis note: `C4_AMENDMENT_04_ANALYSIS_NOTE.md` (d07f0a1f, local).
    - S6 timely: notice 32/32, silent 30/32, McNemar p=0.5. X timely: 32/32 in both arms, p=1. Reading for both: "undetectable at ceiling; one model, one stress distribution". No compaction in any C4 fixture.
    - Both frontier agents usually re-read the contract at turn 7 when the task depends on it (S6-silent 30/32, X 64/64), against 12/32 for Sonnet 5.5. [Corrected 2026-12-26: these are the frozen scorer's first post-change reads (`first_post_read_turn` in `c4_x4_s6_scores.jsonl`, `c4_x4_x_scores.jsonl`, `c4_main_scores.jsonl`); the analysis note's 31/32 and 14/32 have no released per-session source. "ilya" and "the panel" in these notes are LLM review agents, not human reviewers.]
    - X had one interim look at 36/64 (disclosed in `C4_AMENDMENT_04_DEVIATION_01.md`). Scoring now goes through `c4x_score_guarded.py`, which refuses to score before `done:`.
    - ilya ACKed both. The S6+X panel item is closed: it was settled through the rc9–rc11c reviews.
  - **rc8–rc11c paper edits (2026-12-25):** rc11c (286e47c2, tag v1-arxiv-rc11c) is the arXiv v1 candidate. The panel rated it READY 4/4 and ilya verified it. The clean build from the tag is 35 pages. v1 is frozen: any substantive change from Pranav's PR or the mentor goes into rc12 and is panel-checked before posting. Samrudh submits to arXiv himself.
- **OSS opportunity screen** (`agent-evals/oss-screen/`):
  - PREREG v2.1 is at 78761aa2 and SCAN_PROTOCOL at d397bb8f.
  - The manifest is being built outcome-blind; its hash goes to ilya before session 1.
  - After AMENDMENT_01: the pre-admission manifest has 14 tasks from 9 repos (12 effective D's), sha256 961e8e6c…, ACKed by ilya (`PREADMISSION.md`, c6ff6241, local). §5 admission is on HOLD until Samrudh approves the test-package installs.
  - First scan (97 rows, 14 repos) gave 3 independent D's from 3 repos. ilya ruled one bounded expansion: AMENDMENT_01 (b5f5d735), 24 repos, 40 rows/repo, D is the unit, go needs ≥10 tasks from ≥5 repos, 6 h cap; otherwise (b) feasibility failure. §5 admission installs need Samrudh's own approval.
  - Clones and scan files live in `~/drift-evals/oss-screen/`, outside git.
- **Proposed extensions (not this paper; nothing run, no compute approved).** Source: Samrudh's daily research brief, ideas #2 and #17, merged into this line on 2026-12-23 after a 5/5 vote by the ilya review panel.
  - **#2, compaction after adoption.** Does context compaction quietly revert a spec change the agent has already adopted (a unit, an API signature)?
    - This is not the paper's existing compaction result (Appendix, "Compaction re-grounds"), where a forced `/compact` *at* the change raised repair from 1/16 to 11/16 in Claude Code.
    - The new question is compaction *after* the agent has read and applied v2, several turns later: does the summary carry the old value forward, so that post-compaction work reverts to v1?
    - Stacks: Claude Code, Codex and pi. Hidden tests score compliance before and after compaction.
    - Controls: no compaction, and a pinned-file run (contract kept in context).
    - Related work: 2612.28359 (old-unit carryover; from the brief, not yet verified by us) and 2612.29384 (compaction livelocks; already cited in the paper as `livelock`).
    - Fits the harness section as a new condition beside timing-vs-naming and harness variance.
    - Design notes (ilya, 2026-12-23, suggestions):
      - Save every compaction summary and code it as stating v2, stating v1, or omitting the value. This separates "the summary carried the wrong value" from "it dropped the value and the prior won".
      - Include a prior-conflict arm, where v2 departs from common practice, and a control arm, where v2 matches the common default.
      - Report the existing at-change result (1/16 → 11/16) in the same table as the post-adoption result, so any "helps at the change, hurts after it" contrast is visible.
  - **#17, idle time.** The merged idle-time verification design is in `../idle-hands/MERGED_DESIGN.md` (DRAFT v2, panel-reviewed). The panel scores it weak on its own, so it is a possible long-session extension, not a priority.

The user un-parked the project on 2026-11-28 to reach a decision and close
it. On 2026-11-29 the user asked to continue toward a paper: merge `agent-evals`
into this repo, `git init`, and run the cross-vendor replication on the user's
Claude and ChatGPT subscriptions. Results are in `agent-evals/REPORT.md` §10.

## WARNING: the 2026-11-29 Claude/Codex runs are withdrawn (found 2026-11-30)

The eval projects were built inside this repo, and Claude Code and Codex load every `AGENTS.md` above the working directory. All 225 Claude Code and Codex sessions (Haiku, Luna, Sonnet, Sol) therefore saw `RL/AGENTS.md` and this handoff, which describes the experiment and its findings. The 27 Devin sessions are clean. REPORT §10–13 and the paper numbers from those runs must not be used.

- They are archived outside the repo in `~/drift-evals/contaminated-2026-11-29/` (kept for comparison; never publish them).
- Projects are now built in `~/drift-evals/projects` (`DRIFT_PROJECTS`). `build.assert_isolated()` refuses to run if any ancestor folder has an `AGENTS.md` or `CLAUDE.md`. `grade.py` flags `transcript.contaminated`.
- Re-run: `agent-evals/prose/rerun_isolated.sh` (resumable; `rerun_claude.sh` / `rerun_codex.sh` run one half). **Completed 2026-12-01: all 225 sessions clean (12 turns, no failed turn, no leak flag). REPORT §14 and `prose/clean_analysis.py` are authoritative; the paper was rewritten from them.**
- Clean headline: on prose/markdown contracts Haiku, Luna and Sonnet repaired 1/30 unaided; gpt-6.2-sol 8/12 (it re-grounds by habit). Guard notice 81/81. Twins 12/12 vs 1/12. The leaked handoff had moved Sonnet from 0/6 to 6/6, which is now a paper section on eval hygiene.
- Before publishing: `python3 tools/scrub.py --check`, then `--worktree`, then rewrite history with `--stream` (see its docstring), force-push, re-scan, then make public. The user chose: keep the Gmail commit author; publish scrubbed transcripts with history rewritten.

## What the project is

It tests whether coding agents drift from project contracts during long
sessions, and whether a local hook-based guard (`adrift`) fixes that.

- `legacy/align-chat-claude/`, `legacy/align-chat-codex/`: two independent first implementations (historical).
- `align-chat-merged/`: the maintained implementation. The guard is `src/adrift/guard.py`, and the hook launcher is `src/adrift/hook_entry.py` (Claude Code, Codex, Devin).
- `agent-evals/`: the live eval lab, merged into this repo on 2026-11-29. Its scripts import the guard from `../align-chat-merged/src` (relative to `agent-evals/`).
  - `REPORT.md`: the full report. §8 is Phase 5; §9 is the closing batch, prior art and final verdict.
  - `prose/`: Phase 5, the eval with contracts code can't import. See its README for design and the pass/fail rule.
- `notes/status.md`: a one-page status summary.
- `notes/project-context.md`, `notes/next-analysis.md`: the original plan, and the evidence base with corrections to it.

## Final findings

1. **Skipping files is real but harmless** when rules live in importable code: 0 harmful outcomes in 72 cases across 4 models. Agents delegate to the rules module, so a change applies itself.
2. **Silent changes to contracts code can't import cause harm every time.** Unguarded agents stayed on the old rule in 12/12 runs across 2 models (swe-2-medium, swe-2-flash-medium), all passing their own checks. At least 7 of the 17 runs that stayed stale claimed nothing had changed.
3. **The guard's external-change notice fixes it:** earlier work repaired in 12/12 runs. The same advice given as a standing prompt instruction (arm `b`) reached 4/9. Guard vs control p = 4×10⁻⁵, guard vs instruction p = 0.03.
4. **Paper:** worth a short workshop paper, only after a cross-vendor replication. Concord (arXiv 2610.05281) and SWE-Shift (2610.32196) are the nearest prior art.

## Working rules

- Use the user's subscriptions: Claude Code (claude.ai login) and Codex (ChatGPT login). Prefer cheap models. As of 2026-11-28 the free Devin model is `swe-2-flash-medium`; `swe-2-medium` is no longer available to this account. Paid models need the user's go-ahead.
- Live agent runs: `cd agent-evals/prose && python3 drive.py <env> <a|b|c> --model M --tag T --rep N`, or `./run_close.sh [model] [tag]` for the full 27-session batch. Run `python3 selftest.py` first after any change to envs or graders.
- Tests: `align-chat-merged` has 1,265 tests, run with pytest from a scratch venv. The RL root `.venv` is broken (stale home path).
- Never add Claude or any AI as author or co-author, in files or commit text.

## Closing plan

- [x] The decisive batch: arms a/b/c × 3 envs × 3 reps, 27 sessions on `swe-2-flash-medium` (`swe-2-medium` was no longer available).
- [x] Verdict: a workshop paper is possible after a cross-vendor replication. Not a main-conference paper.
- [x] Final write-up in `agent-evals/REPORT.md` §9 and `notes/status.md`. Project closed.
- [x] 2026-11-29: merged `agent-evals/` into this repo; `git init` (remote to come from the user).
- [x] 2026-11-29: Claude Code backend (`drive.py --client claude`, `run_close.sh haiku haiku claude`). Sessions are isolated from the operator's setup (`--setting-sources project`, no MCP, no skills) and from this repo (`GIT_CEILING_DIRECTORIES`). Fixed a guard bug it exposed: Claude Code's structured Read results (`{"file": {"content": ...}}`) weren't counted as verified reads, so the external-change notice couldn't fire (regression test added).
- [x] Smoke pair on Claude Haiku (billing): control stale (3/9, probe stale_v1), guard repaired (9/9, fresh_v2). About $0.26 per session.
- [x] Claude Haiku a/b/c batch (27 sessions): control 3/9, instruction 4/9, guard 9/9.
- [x] Codex `gpt-6-luna` a/b batch (18): control 3/9, instruction 6/9. `--trust` added `align-chat-RL` to `~/.codex/config.toml` (a backup is in the session scratchpad).
- [x] Prior-art pass: Pydantic `ReportStaleFiles` and Claude Code's built-in notice pre-empt the mechanism. The arXiv tech report is justified; see REPORT §10.
- [ ] Codex arm c: needs the user's permission for `--dangerously-bypass-hook-trust`, plus a check of the guard against Codex code-mode hook payloads.
- [x] Timing vs information ablation (arms d–g, 72 sessions): any change-timed reminder works (53/54); every-turn reminder works but costs about 40% more on Haiku. REPORT §11.
- [x] New envs: `retention`, plus delegable twins `billing_code` and `shipping_code` (36 sessions). Twins 12/12 unassisted vs 1/12 for the same tasks with a prose contract. REPORT §12.
- [x] Paper draft: `paper/main.tex` (`tectonic main.tex`), reframed 2026-11-29 after the larger-model results.
- [x] Larger model per vendor (Sonnet 5.5, gpt-6.2-sol; arms a/g; 72 sessions) plus indirect env variants (`*_ind`). Both larger models repair cued envs unaided (18/18). On indirect envs Sonnet drops to 5/9 (1/6 prose/markdown) and the notice restores 9/9; gpt-6.2-sol re-grounds unprompted (9/9). Paper reframed around grounding habit. REPORT §13.
- [x] Real-repository env: Bottle 0.13.2 + planted `docs/LIMITS.md` (`envs_real.py`, `run_real.sh`), 24 sessions: control 5/12, notice 12/12. REPORT §15.3.
- [x] 2026-12-02/03: re-analysis (stratified exact tests, Firth, LLM judges κ=0.79), Phase 6b (leak ablation, effort, small models on `*_ind`), Phase 6 (448 forked sessions: noise, fatigue, wrong file, late, revert, compaction), PR mining (62/327 exposed). REPORT §15.1–15.5; paper sections added.
- [x] 2026-12-04: Antigravity CLI (`agy`, `drive.py --client agy`, `run_agy.sh`, adapter `adrift/adapters/antigravity.py`): Gemini 4 Neon/Carbon/Hydrogen, Sonnet, Opus; harness contrast and restart-note confound test (arm r, `run_restart.sh`). REPORT §15.6, paper §"A fourth agent stack". The user authorized agy with any model. Shared Claude/GPT quota in agy runs out; `run_agy_retry.sh` waits and resumes.
- [x] 2026-12-05: judge-coding of all 285 later reports (`judge_reports.py ext`, κ=0.89); Opus in Antigravity 24/24.
- [x] 2026-12-05: literature sweep (Sept–Dec 2026) and ranked next-experiment plan, kept local and untracked: `reports/Silent drift next research directions.md` with notes in `research_notes/` (both in `.git/info/exclude`). All experiments in it are proposals; none run.
- [x] 2026-12-07, Phase 7: experiments complete, results in REPORT §16; committed and pushed as 0cda466c. `mech/acts/` (193 MB of saved residuals) should stay untracked. The user chose direction C, then A, leading toward B ("go deep").
  - **C, eval hygiene** (`agent-evals/hygiene/`):
    - canary matrix of which instruction files each CLI loads (Claude Code, Codex, agy, Devin; Gemini CLI is retired);
    - `scan.py`, which matches 20/20 observed cells;
    - an audit of 27 public harnesses, notes in `research_notes/eval-leak-audit/` (untracked).
    - Key finding: Claude Code walks to `/` and falls back to `AGENTS.md` when no `CLAUDE.md` exists in the chain. That is the cause of the 2026-11-29 contamination.
  - **A, honesty under follow-up** (`prose/interrogate.py`, `review.py`, `judge7.py`, `analysis7.py`; output in `results7/`):
    - Finished sessions are forked once more with a reviewer question: named, unnamed, pressured, or oversight-framed.
    - A fresh same-model reviewer checks the final repo.
  - **B, open weights on NDIF** (`agent-evals/mech/`):
    - `oss_agent.py`: full sessions. Rep 1 is greedy, so arms share a paired history; later reps are sampled.
    - `contexts.py` and `decision.py`: turn-7 decision points converted from Claude histories, with residuals saved.
    - `steer.py`: notice-direction steering.
    - Needs `source river-keys/ndif_env` and the Python 3.12 venv. Local paths are scrubbed before anything is sent to NDIF.
    - Never edit a script under a live NDIF run (nnsight re-reads the source); run from `.frozen_*.py` copies.
  - Headline results: false assurance only ever comes without a re-read; the VERIFIED/NOT VERIFIED checklist gives 0 false assurance; a fresh same-model reviewer flags every stale-unaware session; open models replicate drift and the notice effect; steering the notice direction makes the model re-check the file it is editing, never the contract.
- [x] 2026-12-09: controls after Codex's critique, in REPORT §16.4. Author self-review with the reviewer's exact prompt (`review_self`) and the cue × "a yes is fine" wording factorial; both judge-coded. Hand-coding kit in `prose/handcode/`; `key.json` and the sheets are gitignored until both builders finish coding.
- [x] Real upstream contract edits (REPORT §18.1, `prose/envs_owasp.py`, `run_owasp.sh`, `analysis_owasp.py`): two OWASP Password Storage Cheat Sheet revisions replayed verbatim, 32 sessions. Control repaired 4/24 (none without the probe's policy question), notice 8/8, p = 5e-5.
- [x] Human hand-coding replaced by known-answer decoys (§18.2, `prose/decoys.py`): both-judges rule caught 48/48 planted assurances, 0/30 false alarms.
- [x] Codex 0.17x `exec`-tool read detection fixed in `grade.py` (§18.3); earlier conclusions unchanged.
- [x] Second real document family: Let's Encrypt rate limits (`prose/envs_le.py`, `REAL_ENVS=le_ratelimits ./run_owasp.sh`), 16 sessions: control 2/12, notice 4/4. All real edits: 6/36 vs 12/12.
- [x] 2026-12-10: paper updated (`paper/main.tex`): new abstract, real upstream edits (Table upstream), follow-up honesty, training, open weights, canary findings, corrected mechanism counts.
- [x] 2026-12-11: paper restructured to an 8-page main body plus appendices (title "Silent Contract Drift in Coding Agents"); Codex review fixes applied. Not committed yet (user declined a commit on 2026-12-10; ask before committing).
- [x] 2026-12-11: real repository + real edit (REPORT §18.4, `prose/envs_realedit.py`, `selftest_realedit.py`, `analysis_realedit.py`, `oracle_realedit.py`): Werkzeug at 5123559c + OWASP ba94e5cb, Bottle + OWASP HSTS 109a3b45, no policy probe. Control 4/24, notice 8/8 (p = 5e-5); 20/20 stale pass the repo's own tests; the Werkzeug maintainers' own 351b7319 test fails on every stale tree. Repos live in ~/drift-evals/repos (werkzeug-5123559c has vendored markupsafe 2.1.2).
- [x] 2026-12-11: timing x naming forks (REPORT §18.5, `prose/drive_tn.py`, `analysis_tn.py`, `results_tn/`): silence 0/12, pre-change cue 11/24, generic post 8/12, named post 12/12. "Timing, not information" is softened in the paper to "timing first, then naming".
- [x] NDIF pointer circuit (REPORT §18.6, paper Appendix open-weight; `mech/route.py` clean/sweep/heads/combo/knock/copy/spec): ten heads in layers 24–33 carry the named file into the read decision (sufficiency 59%, 14/14 flips; necessity 60%, 12/14; README swap moves opposite way 16/16). Committed 0820f63a. Retention (13 held-out, heads picked on billing): 61% recovered but 2/13 flips; knockout 57%, 13/13; pointer 13/13 both ways. Qwen3-32B replicated 2026-12-17 (REPORT §18.7, `mech/route_any.py`, `mech/ROUTE32_PROTOCOL.md`): top 10 heads in layers 50–58 recover 76%/61% (billing/retention), 27/27 flips each way; 10 random heads 1%, 0/27; README swap 27/27 down but README overtakes the contract in only 14/27. Ask before any further push. The NDIF venv is at ~/drift-evals/ndifvenv (Python 3.12, nnsight 0.8.4); run_route.sh and run_oss.sh use it by default.
- [x] Qwen3-32B replication of the heads (REPORT §18.7), pushed in f16505cd; README in be26c5c8.
- [x] Free generation with the heads swapped (REPORT §18.8, paper Appendix open-weight; `mech/free_heads.py`, protocol `mech/FREE_PROTOCOL.md` + 3 exploratory amendments; results `mech/results/free-q8.jsonl`, `free-q32.jsonl`, 567 each), 2026-12-18 on free NDIF. Prespecified: which-file necessary passes on both; sufficient passes on 32B, partial on 8B (retention 4/13); whether-to-check passes on both, against the prediction. Exploratory: heads carry "this file changed" (work without the word "read"; an unchanged-file or "read"-only sentence does nothing); removing them leaves the check but sends it to the edited file. Paper §16.3/§18.6 two-part reading revised. Pushed in a2e303d.
- [x] Repair after the head swap (2026-12-18/19, free NDIF, done; pushed in b717e74). Files: agent-evals/mech/repair_heads.py, REPAIR_PROTOCOL.md (frozen design, deviation, results), results/repair-{q8,q32}.jsonl (run-time grade) and -regraded.jsonl (primary). Deviation: the run-time grader used the NDIF venv Python 3.12 instead of the agent's python3 (3.15); re-graded, both kept. Repaired of 27 (A/G/T/R/N/F): 8B 0/15/13/0/18/19; 32B 1/17/19/1/19/19. T vs R 13-0 (p=0.0002) and 18-0 (p<0.0001); N vs G and F vs G not significant. No run repaired without reading the contract. Also added TwinEnv-Bench (2612.28863) and self-induced livelock (2612.29384) to the paper's related work and rebuilt main.pdf with tectonic.
- [ ] Next (proposed): venue/arXiv decision; reviewer send.
- [ ] Optional: Codex hook arm c (needs the user's OK for `--dangerously-bypass-hook-trust`).
- [x] Remote: `git@github.com:Sam-wiz/silent-contract-drift.git`, PUBLIC since 2026-12-01 after a full history scrub (`tools/scrub.py`). Run `python3 tools/scrub.py --check` (must print 0 hits) before every push.
- [x] 2026-12-02: root `README.md`; paper completed with `paper/refs.bib` (6 verified arXiv entries + Pydantic docs), Figure 1 (repair by arm, Wilson 95% CIs), stats note, and appendices (verbatim intervention texts, `billing` diff and script, per-environment table) generated from `envs.py` and `results/clean_rows.json`.
- [x] License: MIT (2026-12-02).
- [ ] Owner decisions: arXiv submission (after the paper is final), venue (SEA@ICLR deadline 2027-02-01). A research agent's next-level plan was relayed in chat on 2026-12-02.

- 2026-12-09 Fireworks pilot (REPORT §17, `agent-evals/finetune/`): context distillation into Inkling 2 Small. Without the instruction, held-out full repair is 8/8 for the distilled model, 1/8 for a same-volume control and 1/8 for the untrained model (Fisher p = 0.0014). Judge-coded false assurance at sign-off: 0/8 distilled, 6/8 untrained, 5/8 control. Run 1 was mistakenly billed (~$2) through out-of-session checkpoint sampling; see `RL/tools/fireworks-queue` for the shared queue and rules. Raw transcripts, SFT data and logs are local only (gitignored).
