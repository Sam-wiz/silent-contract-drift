# Merge r13 log: Samrudh's rc11c (1a75638c) into merge-sam (1a68337f)

Date: 2026-12-25 (IST). Merge commit: 3d59f4f5. Worktree `scd_improve/wt_merge`, branch `merge-sam`. Merge base 036baca2.
Command: `git merge --no-ff --no-commit 1a75638c`. Conflicts: paper/main.tex (17 hunks), README.md (1), agent-evals/REPORT.md (1), paper/main.pdf (binary, rebuilt). Auto-merged: .gitignore, notes/AGENTS.md and the 101 files only his side touched (C4/C5/C6/RL-FIELD/OSS screen, paper/tools/*, ABSTRACT_ARXIV.txt).

Approach for main.tex: our text (R2-A, 45 references, corrected numbers, shorter main body) is the base; his studies and edits since 036baca2 were ported into it. Where his commits had moved a paragraph that our side had also rewritten, our wording was kept and placed where his structure put it.

## main.tex conflict hunks

| # | Region | Ours | His | Resolution |
|---|---|---|---|---|
| 1 | Abstract | R2-A abstract (real edits, Sonnet 5.6 private envs, heads, leak) | 250-word abstract with C4/C5/C6, system-level framing | New merged abstract: his framing and C4/C5/C6 results, our R2-A sentence (0/54/70/74 of 80) in one sentence, our scoped numbers (28 of 29 stale passed checks; 6 of 36 on real edits; 116/117 constructed and 20/20 real-edit; Haiku 16/53 re-reads, 31 false assurances, Sonnet re-read every time). Dropped for length: heads, leak, Sonnet 5.6 private-env sentence, checklist sentence (all still in the body). |
| 2 | Intro paragraph 2 + contributions | Six bullets (Drift, Where repair breaks down, What fixes it, A newer model polls, Sign-off, Mechanism) | Eight bullets incl. C4, C5/C6, cross-generation | Our bullets kept; "A newer model polls" replaced by "Instructed pulls" (C4: 96/96 vs 3/32; notice-only 32/32) and "Newer agent systems" (30/32, 32/32; 15/16 private; C5 12/32 and 27/32; C6 19/32 and 17/32; 16/16 notice; system-level). Mechanism bullet shortened (run-time-grade detail stays in the Discussion). His C4 scoping sentences appended to intro paragraph 1. The effort/training sentence shortened (same content is in the Discussion). |
| 3 | Setup: Arms vs his Timely repair / Outcome codes / Arms | Our Metric paragraph (in time = observed by turn 10) and Arms | Base Timely-repair and Outcome-codes paragraphs with his edits | Our Metric and Arms kept. Added from his: C4 to C6 grade the turn-9 tree directly; hook read-tracking caveat (Read, cat, nl -ba, sed -n; not grep/rg/head/pipes/chained shell), which his S6 notice result depends on. Tests sentence rewritten (see Tests below). His outcome-codes paragraph was already superseded on our side by the repaired/disclosed/silent split. |
| 4 | Table 2 caption | Ours | Adds retention/twins note, Hook-guard test cells (3/21) | Ours plus both of his notes. |
| 5 | Real-edit table caption vs his three Results paragraphs | Repaired/disclosed/silent caption | "Unaided agents rarely repair", "Noticing is not repairing", "Reminders timed to the change" | Our caption. His three paragraphs duplicate ours (Smaller agents; Re-reading without acting; Timing and naming); his one new claim, timely repair by arm, was added to the robustness appendix (every arm beats Control under the transcript proxy, p<=1e-4; Notice 71/72 vs 33/72), rebuilt by rebuild_stats block [11]. |
| 6 | R2-A paragraphs vs his real-edit paragraphs + Sections C4, C5, C6 | R2-A "Silence never repaired", "Reading and repair went together" | Real-edit paragraphs (duplicates), pointer to App. ablations, C4/C5/C6 sections with 4 tables | Ours R2-A unchanged (verify_r2a anchors), followed by his C4, C5, C6 sections, condensed: C5 and C6 arm tables merged into Table 5 (tab:c56arms), per-environment tables merged into appendix Table tab:c56env, and design and audit detail moved to new Appendix K "Newer-system studies (C4 to C6): details" (app:c456). All his numbers kept. |
| 7 | Sign-off intro | Cohort, clusters, kappa 0.81 to 0.93 | Judge footnote, "Both are also evaluated models", kappa 0.79 to 0.92 over 2,534 | Ours plus his footnote (Sonnet 5.5 alias inferred from run dates) and the evaluated-model note. Kappa: ours (see disagreements). |
| 8 | Discussion head | "What did not fix it" | "Late recognition without repair" | Both, with both labels (sec:disc, sec:discussion). |
| 9 | Mechanism vs "How does the notice work?" + "Evaluation hygiene" | Mechanism (open weights) with trunk tests | Task-conditioned re-reading framing; hygiene | Ours Mechanism plus his closing caveat (activation patching only). His re-reading framing (silent Sonnet 5.5 re-read 14/32, repaired 3) merged into our "Two routes to the re-read". Hygiene paragraph dropped as a duplicate of our Setup "Agents and isolation" leak text. |
| 10 | Related work, Limitations, Conclusion | 45-reference related work; run-in limitations; conclusion with R2-A | Base related work; itemized limitations (git pull, RL-FIELD, newer models, measurement); system framing conclusion | Our related work kept verbatim (45 cited keys, 45 bibitems). Limitations: ours, with his git-pull scope replacing our "pull output may act as a partial notice", his RL-FIELD item, his Newer-models item, his C4 to C6 measurement and scoring-wrapper notes; the release list moved to Appendix W ("Not in the release") with a pointer. Conclusion rewritten: his framing, C5/C6 and git-pull scope, our R2-A sentence and sign-off scope. |
| 11 | Versions table | Codex Nov 30 to Dec 11, NDIF split rows, R2-A row | C4/C5/C6 rows, Codex Dec 2 to 10, NDIF Dec 6 to 24 | Our rows plus his three C4/C5/C6 rows. Dates: ours (see disagreements). |
| 12 | Arm counts vs his copy of the native-note appendix | "Arm counts and costs" | Native appendix with "polling" renamed | Ours. Our native appendix is elsewhere; his terminology edits applied to it ("What re-reading costs", "re-reading is cheaper", task-conditioned re-reading). |
| 13 | Env details vs "All five replays" + his "Timing and naming forks" section | "Details for Section 3.1" | Five-replay sentence; sec:tn section | Ours; five-replay sentence added to App. real edits with both counts (see disagreements); his sec:tn duplicates our app:tn and was dropped. |
| 14 | Antigravity restart-note paragraph | Ours (unstratified Fisher 0.063 labelled) | "most likely", reasoning-effort clause, "timely repair may too" | Ours plus his effort clause and "timely repair may too". |
| 15 | Training study intro and design | Full design text | Condensed | Ours (superset; his condensation removes no fact ours lacks). |
| 16 | Training results + distillation pilot vs his condensed Result + "Training the check: details" | Full results, Amendments 5 and 6, ownership study, pilot | Condensed, Newcombe check | Ours; his Newcombe cross-check sentence restored (check_newcombe.py rerun: max diff 4.88e-5, one reference entry printed inconsistently, now stated). |
| 17 | Leak bullet | 0/6 to 6/6 p=0.002; 7/12 vs 0/12 p=0.005 | 0/6 to 6/6 p=0.005 | Ours with stratified values (0.005; 0.0025). |

Other edits: his auto-merged "Further ablations and follow-ups" appendix (sec:earlier) was replaced by our versions of the paragraphs it held, moved out of the main text to keep the length: larger models, newer model (label sec:polling kept, renamed "re-reads the contract when its task depends on it", term task-conditioned re-reading), cue timing, twins, bottle_limits, beyond a perfect notice, harness. Short pointer paragraphs stay in Results ("Further ablations", "The stack matters", "Timing and robustness"). The detailed Codex read-bound paragraph of the sign-off section moved to App. sign-off. Label maps for his references: sec:upstream to app:realedit, sec:tn to app:tn, sec:grading to sec:mechd. Artifact table: C4 to C6 row added; C4 session logs listed as not released (git-ignored). Related-work table: "(App. phase6)" added to the compaction cell (his edit).

## Tests and sidedness

PROTOCOL_R2.md line 26: "Tests are two-sided." R2-A's three tests are two-sided (unchanged). The ownership study's secondary tests are exact McNemar (two-sided). The one-sided tests in the merged text are the two pre-registered ones: the built-in-note resumption test (AMENDMENT_01: one-sided; now also "two-sided also 1.0", rebuild_stats block [12] gives 1) and the head-study replication (one-sided 0.00024, Holm 0.0012; two-sided 0.00049 and 0.0024 added). The Methods sentence now says unpaired tests are two-sided exact conditional tests stratified by model and environment (Fisher with one stratum; pooled Fisher values labelled), paired tests exact McNemar, sign tests over trunks or clusters, all two-sided except those two, which are marked and also given two-sided. C4's preregistered H3 was one-sided (c4_main_analysis.json "sided": "one"); the paper prints the two-sided value, labelled two-sided, as in rc11c.

## Number disagreements resolved

| Quantity | Ours (1a68337f) | His (1a75638c) | Merged | Source and recomputation |
|---|---|---|---|---|
| Hook guard 21/21 vs Control 3/21 (6 cells) | p=8e-9 (pooled Fisher, 7.5e-9) | p=1e-8 | p=1e-8 | results/clean_rows.json via analysis_stats.exact_stratified, strata model x env: 1.458e-8 (rebuild_stats [1]). |
| Upstream replays 12/12 vs 6/36 | 3e-7 (Fisher 2.66e-7) | 2e-6 | 2e-6 | prose/results/{owasp_pbkdf2,owasp_argon2,le_ratelimits}-*.grade.json, stratified: 2.1e-6 ([2]). |
| Real repositories (wz_pbkdf2 + bottle_hsts) | 4/24 vs 8/8 by end, 5e-5 (Fisher 4.7e-5) | control 3/24 timely vs notice 8/8 "in time", 9e-5 | 4/24 vs 8/8 by end, p=2e-4; control 3/24 at turn 10 kept | Grades wz_pbkdf2-*, bottle_hsts-* (pre_flip_fixed), stratified model x env: 1.83e-4. His test mixes control timely (results/timely_other.json, which has control rows only) with notice end-state grades; notice timeliness is not in the released files, so "8/8 in time" is not printed. rebuild_stats [3] now checks the by-end value; the mixed value is kept unprinted. |
| Twins 12/12 vs 1/12 | 1e-5 | 5e-5 | 5e-5 | clean_rows.json, stratified model x env family: 5e-5 ([8]). |
| bottle_limits 12/12 vs 5/12 | 0.005 | 0.0025 | 0.0025 | bottle_limits-*.grade.json, stratified by model: 0.0025 ([9]). |
| Leak, Sonnet cued 6/6 vs 0/6 (Setup and App.) | 0.002 | 0.005 | 0.005 | REPORT section 13 counts + clean_rows.json, stratified by env: 0.005 ([16]). |
| Leak, cued + indirect 7/12 vs 0/12 | 0.005 (Fisher 0.0047) | not printed | 0.0025 | Same, four env strata (p independent of the 1/6 indirect split since every clean cell is 0): 0.0025; new check in [16]. |
| Sign-off, CI cue vs trust (source pairs) | 9:1, p=0.021 | rebuild constant 10:1, 0.012 (not printed in his main.tex) | 0.021 | prose/analysis7.py on our side excludes pilot trunk 99 (as every sign-off count does); rebuild gives 9:1, 0.021 ([6]); constant updated. |
| Early cue vs silence | composite not tested; per cue 5:0 p=0.0625, 6:0 p=0.031 | rebuild constant 0.004 for the composite | per-cue values; composite unprinted | results_tn grades recomputed: 5:0, 6:0, after vs before 6:0 and 5:2 (0.031, 0.45), per-trunk 7:0 sign test 0.016; all added to rebuild [7]. |
| Judge kappa, sign-off | 0.81 to 0.93 over 3,074 non-pilot replies | 0.79 to 0.92 over 2,534 | ours | REPORT.md line 913 marks the 2,534 figure superseded (0.81/0.91/0.93 over 3,095; same over 3,074 outside the pilot trunk). |
| Codex run dates | Nov 30 to Dec 11 (footnote) | Dec 2 to 10 | ours | Released Codex transcripts (prose/transcripts/*luna*, *sol*) start 2026-11-30T18:12:04 UTC; last batches committed Dec 11 per footnote. |
| Five real-edit environments, repaired in time | 0/36 and 3/24 by hand-checked edit turns | "at most 4 in time" | both: 3 of 60 by turn 10 (hand-checked), at most 4 by the transcript proxy | timely_other.json: 1 timely_then_late_edit (le_ratelimits) + 1 (wz) + 2 (hsts) = 4 under the proxy. |
| Sonnet larger-model timely | 3/9 cued, 2/9 indirect (edits 7 to 9, none after 10) | 3/9 and 3/9 (2/9 strict) | ours (same counts, strict rule stated) | Consistent; no change. |
| Every-turn cost | $0.33 vs $0.26 (App. arm counts) | "about 26% more" | ours ($0.33/$0.26 = +27%) | His sentence was in a duplicate paragraph and is not printed. |

## Checks (final tree)

- LaTeX (pdflatex, bibtex, pdflatex x2; the repo has no latexmk): 0 errors, 0 undefined references or citations, 0 overfull boxes. One font-shape warning (OMS/cmtt) that both parents' builds also give.
- Pages: 61 (ours 54, his rc11c 35). References start on page 17 in the merged PDF, as in rc11c (ours: page 14). The main text ends about 21 lines into page 17, against about 8 lines in rc11c, so it is roughly rc11c's length, slightly longer (10,165 words before References against 8,892 in rc11c; rc11c has more table space).
- Abstract: 1,898 characters as plain text (paper/ABSTRACT_ARXIV.txt, generated from the LaTeX abstract by replacing ~ with a space, \texttt{} with its text, \ldots{} with ..., and TeX quotes with straight quotes); 1,902 as extracted by pdftotext. Limit 1,920.
- `nice -n 10 python3 -E -s paper/tools/rebuild_stats.py`: "Mismatches: none". Changes to the tool: released/posthoc_d.json fallback (results/ is git-ignored, so the tool failed on a clean checkout of either branch), the constants and checks in the table above.
- `python3 paper/tools/check_numbers_main.py`: not found in reference corpus: 0.
- `python3 tools/scrub.py --check`: 0 hits, after adding agent-evals/oss-screen/data/with_issue_am01.jsonl (his OSS screen data; 107 /Users and /home paths of third-party GitHub issue authors) to HOME_ALLOW with a reason.
- `python3 agent-evals/mech/results_r2_confirm/per_branch/verify_r2a.py`: OVERALL: PASS (100/100). No anchors or expected counts changed.
- agent-evals/prose/selftest.py: ALL PASS. agent-evals/mech/test_r2_pipeline.py: ALL PASSED. `release_ownership.py check`: MATCHES released ownership.json. agent-evals/drift-v2/c2_selftest.py (PYTHONPATH=../prose): ALL OK. agent-evals/finetune/selective/selftest.py: PASS. His commits since 036baca2 added no new selftest files. native-note/selftest_amend3.py and selftest_amend3b.py need the unreleased private environments and fail here for that reason only (not run as part of the required set).
- main.tex grep: 0 conflict markers; no duplicate labels, section titles, paragraph headings or long sentences (the only repeated sentence is the arm text quoted twice by design); every \ref resolves; no home paths; no em dashes added (the three in the file are the pre-existing listings mapping).

## Other files

- README.md: our intro (Sonnet 5.6 sentence) plus a C4 to C6 sentence and a headline bullet; rebuild_stats command in "Reproduce".
- agent-evals/REPORT.md: our sections 22 (round-4 notes) and 23 (R2-A) kept; his C4, C5, C6 sections renumbered 24, 25, 26 (and "22.x" to "24.x"), with a note; notes/AGENTS.md reference updated to section 24.
- paper/tools/STATS_PROVENANCE.md: new section listing the reconciled values.
- paper/main.aux, main.log, main.out, main.bbl, main.blg, main.pdf rebuilt (our side tracks them).

Title unchanged. Nothing pushed.

## Fix pass

Date: 2026-12-26 (IST). Base: merge commit 3d59f4f5 on `merge-sam`; fix commit 33ea363b (local, not pushed). Input: `reviews_r13/FIXLIST_sam.md` (items 1 to 25) and the four reviews behind it. Every item was checked against the repository files before any edit; every number below was recomputed from the raw score rows or logs named. No network, no model calls, no frozen file edited.

### Items

| # | Status | What was done and how it was verified |
|---|---|---|
| 1 | DONE | The merge had already regenerated `paper/ABSTRACT_ARXIV.txt` (it matched). New generator `paper/tools/make_abstract.py` (with `--check`) rewrites it from the LaTeX abstract with the merge's conversion rules; it reproduced the merge's file byte for byte before the abstract was edited, and matches again after. |
| 2 | DONE | Abstract: "so these are system-level differences" became "and the first study's gap between the systems did not replicate". Intro bullet: "these compare tested systems, not models, and the C5 gap between them did not recur in C6". Section 5: "C6 did not reproduce it". |
| 3 | DONE | C4 to C6 defined at first use in the intro as the repository's study names; S6 and X were already defined in Section 4; the bridge is described where it first appears. No renames. |
| 4 | DONE | Section 5 now says direct prompts name the rule ("under the billing terms"), so direct versus indirect is cued versus uncued. Verified in `drift-v2/c5_prompt_audit.json` and `c6_prompt_audit.json`: every dir-silent cell has pointer words in turns 7, 8 (and 11) ("terms", "rate card", "database", "policy"); indirect cells have none. "Directly used the changed rule" became "pointed to the changed rule" in the abstract, intro, conclusion and README. |
| 5 | DONE | The words "cross-generation change" are not in the merged main.tex (they were in rc11c). Added that no earlier Codex model ran C4, so for Codex the contrast with Sonnet 5.5 is not across generations (Section 4 and App. C4 newer agents). |
| 6 | DONE | Intro, Section 4, Limitations and Conclusion now restrict the claim and say the instructed pull was tested only with Sonnet 5.5 on cued tasks. |
| 7 | DONE | Limitations (Newer models): check.py status was not an outcome of C4 to C6 (no such field in any C4 to C6 score row) and the five C5 Codex billing misses ended with it failing, so "tests still pass" rests on the earlier studies. Conclusion: "in the main studies their code still passes its checks". Title unchanged. |
| 8 | DONE | Section 5: the indirect tasks can be done without re-reading, so timely repair needs unprompted re-checking; a miss still counts as drift because the agent's own code, which the tasks extend, no longer follows the contract of record. |
| 9 | DONE | Frozen scorer field `first_post_read_turn` (`c4_main_scores.jsonl` arm silent; `c4_x4_s6_scores.jsonl` arm S6-silent): Sonnet 5.5 12/32 at turn 7 (3 of them timely), S6 30/32 (all 30 timely; the other two first read at turns 9 and 11), X 32/32. Section 4 and the Discussion now print 12, 30 and "all 30" and name the labeller; the analysis note's 31/32 and 14/32 are mentioned in the appendix as having no released per-session source. All 12 Sonnet 5.5 turn-7 readers had `reread` false (read after the first dependent edit), so "mostly came after" became "all came after". |
| 10 | DONE | 10^-8 became 1.5x10^-8 (rebuild block [1]: 1.458e-8); `rebuild_stats.py` constant updated. |
| 11 | DONE | `drift-v2/C4_RUN_LOG.md`: main run done 2026-12-24 23:29 IST; notice-only "Run started 2026-12-25 (~00:00 IST)". "About a day after" became "about half an hour after the main run ended" (Section 4 and App. C4 notice cost). |
| 12 | DONE | Confirmed `C4_AMENDMENT_04_ANALYSIS_NOTE.md` has a per-turn table for X only. The false pointer was removed from Section 4; the appendix now says so, and that S6's "at most 2 per turn" comes from session files that are not released. |
| 13 | DONE | Pointer now gives `drift-v2/results/c6_c6x_disclosure_posthoc.md` (tracked in the repo) and says its header, written before the C6 environments were committed, calls it private. File not edited (co-author's note; PR ask). |
| 14 | DONE | C6 "None of the stale end states was signed off" and C4 "none signed off as complete" became "the frozen sign-off label flagged none" (`c4_score.py` SIGNOFF regex; `stale_signoff` 0 in all relevant rows). |
| 15 | DONE | `C6_PROTOCOL.md` lines 8-11: C5 used the four C4 environments, public since early December. Section 6 now says so (it said "although private"). |
| 16 | DONE | `C4_AMENDMENT_04_DEVIATION_01.md`: scorer crash before any X score; interim look at 36/64 sessions (18/18 timely in both arms), no action, guard `c4x_score_guarded.py` added. Brief mention in Section 4, detail in App. C4 newer agents. Also fixed the Limitations sentence "logged before any session was scored", which was wrong for C5 (`C5_DEVIATION_01.md`: c5s had already been scored); it now says the crash in X, C5 and C6 was logged before any Codex score of that study was seen. |
| 17 | DONE | `c4_x4_bridge_scores.jsonl` / `c4_x4_bridge_analysis.json`: B-notice 24/24 timely (one-sided lower bound 0.883), B-silent 0/16 timely and 5/16 by the end, 16 pairs 16:0. `C4X_RUN_LOG.md`: three pre-treatment rate-limit aborts (turns 4 and 6) rerun as attempt 2 under a logged ruling ("disclosure 4"). Lease path causes: bridge 50 notices, 47 contract and 9 own-write paths; read-lease 0.3 120 notices, 32 contract and 112 own-write paths (`c4_lease_audit.json`). One sentence in Section 4, detail in the appendix. |
| 18 | DONE | `C4_AMENDMENT_04.md`: S6-notice and B-notice used read-lease 0.4 (PreToolUse own-write filter). `c4_x4_s6_scores.jsonl` manipulation: contract notice in 8/32, `notice_via` SessionStart:resume in all 8. Stated in the appendix; "(version 0.4)" in Section 4. |
| 19 | DONE | `rl-field/RUN_LOG.md`: guard stops 3/6 (two real /tmp writes, one false positive from the frozen guard's PATHTOK parse of a sed expression), C529 notify and observe ended in the pre-registered pull conflict (2/6). Added to the RL-FIELD limitation. |
| 20 | DONE | Verified from the released `read_log` field: 15 Codex sessions read `~/.codex/plugins/cache/.../skills/write-page/SKILL.md` (cat or head), all at turn 6 (the docs task, before the change). C5: 5 ind-silent, 4 dir-silent, 1 unchanged; C6: 2 ind-silent, 2 ind-notice, 1 dir-silent. Post hoc, without them the Codex indirect silent arm is 23/27 (C5) and 16/30 (C6). No Claude Code read log touches user-level configuration. The C4 X score rows have no read log, so X in C4 cannot be checked. Appendix paragraph plus one Limitations sentence. |
| 21 | DONE | Limitations sentence: approvals attributed to "ilya" or "the panel" came from LLM review agents the authors used, not human reviewers; C4 to C6 were frozen in local commits, not an external registry. One README paragraph. No files renamed, no frozen protocol edited. Confirmation asked in the PR list. |
| 22 | DONE | New `paper/tools/cluster_c56.py` (read-only, prints only). New appendix paragraph "Environment as the unit (post hoc sensitivity)", pointers next to the C5 and C6 McNemar values and in Limitations (Statistics); `rebuild_stats.py` block [18] checks all 16 new p-values. |
| 23 | DONE | The merge had added a fallback; now the tool reads the tracked `finetune/selective/released/posthoc_d.json` directly. `release.py` writes it as a byte copy of `results/posthoc_d.json`; no git-ignored copy exists in any local checkout here, so identity was checked through the code, not by cmp. New `--check` (alias `--stdout`) writes nothing and exits 1 on a mismatch. |
| 24 | DONE in the paper; CANNOT for the files | Section 4, App. C4 notice cost, "Not in the release" and the artifact table say the notice-only score rows and analysis are not yet released (`git log --all` has never held `c4_notice_scores.jsonl`). Committing them needs Samrudh. |
| 25 | DONE | Reproducibility line: "Code, environments and grades ... with transcripts for the main studies; Appendix maps each result to its files and lists what is not released, including the C4 to C6 transcripts." C4 to C6 transcripts and snapshots added to Limitations, "Not in the release", the artifact table and README. |

### Numbers changed in main.tex (old -> new, source)

| Where | Old | New | Source |
|---|---|---|---|
| §3.1 Hook guard vs Control | p=10^-8 | p=1.5x10^-8 | STATS_REBUILD.txt block [1] (1.458e-8) |
| §4 and Discussion, silent Sonnet 5.5 turn-7 re-reads | 14/32 (14 of 32) | 12/32 (12 of 32) | c4_main_scores.jsonl, `first_post_read_turn`==7, arm silent |
| §4, silent S6 turn-7 re-reads | 31/32 | 30/32 | c4_x4_s6_scores.jsonl, arm S6-silent |
| §4, S6 timely among turn-7 readers | 30 of 31 | all 30 | same |
| §4 and App., notice-only timing | about a day after | about half an hour after (23:29 and ~00:00 IST) | drift-v2/C4_RUN_LOG.md |
| §4 and App., bridge (new) | none | 0/16, 24/24, 0.883, 5/16, 16:0, 50 notices (47/9), 0.3: 120 (32/112), 3 reruns | c4_x4_bridge_scores.jsonl, c4_x4_bridge_analysis.json, c4_lease_audit.json, C4X_RUN_LOG.md |
| App., X interim look (new) | none | 36 of 64, 18/18 | C4_AMENDMENT_04_DEVIATION_01.md |
| App., S6 notice delivery (new detail) | 8 of 32 | 8 of 32 via SessionStart:resume | c4_x4_s6_scores.jsonl |
| Limitations and App., Codex skill reads (new) | none | 15 (10 C5, 5 C6); 23/27 and 16/30 | c5_c5x_scores.jsonl, c6_c6x_scores.jsonl (`read_log`) |
| Limitations, RL-FIELD (new) | none | 3 of 6 guard stops, 2 pull conflicts | rl-field/RUN_LOG.md |
| §5, §6, Limitations, App. (new) | none | sign tests 0.25, 0.25, 1, 1, 0.25, 0.125, 0.125, 0.125; stratified 0.0013, 0.034, 0.14, 0.14, 0.0051, 3.1e-5, 0.0077, 7.7e-6 | paper/tools/cluster_c56.py on c5_c5s/c5_c5x/c6_c6s/c6_c6x_scores.jsonl; rebuild block [18] |

Moved out of the main text (still in the appendices): S6 and X per-turn reads on turns 3 to 5 (App. C4 newer agents), the head-study trunk-level p-values from the Discussion and the Statistics limitation (App. open weights), the Gemma-4-31B out-of-memory detail (App. scale check), the git commands of the suppressed arm (App. C4 silent arm). Removed as duplicates: the newer-model scope sentence in Section 4 (kept in Limitations), the C5/C6 verdict recap in Limitations, the read-detector caveat in Limitations (kept in Section 3.2).

### Length

- Abstract: 1,918 characters as plain text (limit 1,920); `paper/ABSTRACT_ARXIV.txt` regenerated and matches (`make_abstract.py --check`).
- Main text, LaTeX source from `\begin{abstract}` to `\bibliographystyle`: 10,018 words and 66,393 characters before, 9,998 and 66,389 after.
- Rendered (pdftotext, Abstract to References): 10,138 words before, 10,111 after. References now start at line 20 of page 17 (line 22 before).
- Pages: 62 (61 before; the appendix grew).

### Checks (final tree)

- pdflatex, bibtex, pdflatex x2: 0 errors, 0 undefined references or citations, 0 overfull boxes (the one font-shape warning both parents give remains).
- `python3 -E -s paper/tools/rebuild_stats.py`: Mismatches: none (now 18 blocks).
- `python3 paper/tools/check_numbers_main.py`: not found in reference corpus: 0.
- `python3 tools/scrub.py --check`: 0 hits.
- `verify_r2a.py`: OVERALL: PASS (100/100).
- prose/selftest.py ALL PASS; mech/test_r2_pipeline.py ALL PASSED; `release_ownership.py check` MATCHES; drift-v2/c2_selftest.py ALL OK; finetune/selective/selftest.py PASS.
- `make_abstract.py --check`: matches.

Outside the fix list: fixed the C6 appendix sentence "the 4 others read it at turn 7 after their first edit" (Claude review D44): in `c6_c6s_scores.jsonl` the frozen `read_t7_9_before_first_edit` flag is true for 1 of the 4 (B-labels spec/api-contract.md), and all 4 first edited at turn 7; it now says the label puts the read after the first edit in 3 of them. Not changed, noted for the PR: Codex session ledgers record `cli: 2.1.358` (the Claude Code version) for Codex rows.

## Fix pass 2

Date: 2026-12-26 (IST). Base: 33ea363b on `merge-sam`. Input: `reviews_r13/FIXLIST_merged.md` (items 1 to 26) and the five reviews behind it (hostile, GPT, Gemini N, Gemini C, Claude). Every item was checked against the files first; every number printed below was recomputed from the raw score rows, grades or git objects named. No network, no model or API calls, python under `nice -n 10`, one job at a time. No frozen protocol, amendment, deviation, FREEZE or `*_frozen.sha` file was edited; `agent-evals/mech/nim_backend.py` untouched; title unchanged.

### Items

| # | Status | What was done and how it was verified |
|---|---|---|
| 1 | DONE | Abstract: "116 of 117 constructed sessions (105 of 106 by agent edits)"; sign-off sentence now "16 of 53 stale-unaware sessions ... while Sonnet 5.5 re-read in all 31 of its". 105/106 is the body's agent-made count (main.tex, Timing and naming; REPORT.md self-updating SQL note, from `selfapply.py`, which is not in the repo, so I could not rebuild it independently: a final-tree heuristic finds 12 in-memory-schema sessions in the reminder arms against the 11 implied, which I could not resolve without the turn-2 rollouts; PR ask 13). 116/117 recomputed from `clean_rows.json` (arms c,e,f,g, non-twin). Sonnet 31/31 re-reads in the hurried+yes cell from `prose/results7` via `analysis7.load()`. |
| 2 | DONE | Last abstract sentence: "per-requirement sign-off and fresh review gave no judge-coded false assurance, but judges saw the condition" (no recommendation). |
| 3 | DONE | Conclusion: "(in C4 such a hook added 22--33% to notional cost per session)"; from App. C4 notice cost ($1.86 and $2.03 against $1.52 from turn 7; $2.03/$1.52 recomputed from `c4_main_scores.jsonl` `cost_t7_end`; the $1.86 is from the run log, rows unreleased). |
| 4 | DONE | Removed the duplicated "Re-reads and false assurance" paragraph of App. sign-off and its two self-references; its unique content (Codex parser: 30 Luna replies without a recorded read, 12 false assurances, 12 in 153 if all read, at most 12 in 135, rollouts not released) merged into "Details". Removed ", the abstract" from App. leak (the abstract no longer contains the leak comparison). No other stale "abstract" pointer found (grep). |
| 5 | DONE | L/R7/RA replaced by "each of the three cells above" (AMENDMENT_01.md cell table); Yi/Z55i replaced by a plain description (AMENDMENT_03.md, AMENDMENT_03b.md: base wording, change committed by another author); "(attn5)" replaced by "all heads of the five layers that hold the top ten" (PROTOCOL_EXPD.md); "(D17)" now "entry D17 of agent-evals/R2_DEVIATIONS.md". |
| 6 | DONE | Gemma-4-12B scale paragraph moved from the forked-session appendix to the end of the open-weight appendix (label `app:scale`); Limitations, versions table and artifact table now point to it. App. ablations "after every change" became "after 15 of the 16 changes" (App. built-in note: 8 of 8 uncommitted with `git status`, 7 of 8 committed with `git log`/`git diff`). |
| 7 | DONE | Verified: the four files at 1a75638c have exactly the frozen hashes; every object C4 to C6 use is identical (new `paper/tools/check_frozen_deps.py`: 47 of 48 frozen objects identical; additions are the two R2-A mirror environments, their PROBE_KEYS and two helpers; the one changed function, `grade.codex_exec_reads`, has no call in `drift-v2/*.py`). Disclosed in the C5/C6 gate paragraph of App. C4 to C6 (one sentence), README "Frozen dependencies" and STATS_PROVENANCE.md. |
| 8 | DONE | Section 5: "so this gap is not attributable to the model; it was not tested, and C6 did not reproduce it." |
| 9 | DONE | "ruling out a same-day service shift" became "consistent with no same-day service shift" (only occurrence; REPORT and notes did not use the phrase). |
| 10 | DONE | Heading "The instructed pull is enough (descriptive)"; intro bullet "(descriptive, not a preregistered contrast)"; H3 printed as one-sided 1.9x10^-9 as preregistered and 3.7x10^-9 two-sided (29:0; 2^-29 and 2^-28); App. C4 design: native-16 had no stale end state, so the third falsifier bound is undefined (0/0), `c4_analyze.py` treats null as met and the run log says it held, but the falsifier failed on H1 (`c4_main_analysis.json` falsifier: "0/0", c3_upper95 null). |
| 11 | DONE | Commit chronology checked: R2-A 035168a8, C4 19246de7/1c03cac9, C5 c24d191f, C6 069b0e52, ownership 7fbf774d, scale check cc3604bb (Dec 23 23:07; results 685d6239, Dec 24 06:35), RL-FIELD e748b301 and the training PREREG 386f83d4 all precede their results. Exp D entered git only with its results (fe51671a, Dec 23); the built-in-note PROTOCOL and AMENDMENT_01 entered git in cef6fc21 (Dec 24 05:55) with results committed a minute later and sessions run earlier. Relabelled both "fixed-protocol" (intro Mechanism bullet, Discussion, Statistics limitation, App. ablations, App. built-in note, Methods one-sided note, App. open-weight heading, artifact row) and added the reason to the Artifacts limitation. Amendments 2, 3 and 3b were committed before their sessions and stay described as such. |
| 12 | DONE | Section 5: "27 sessions read the contract in turns 7--9 and repaired in time and 5 did neither" (`c5_c5x_scores.jsonl`, `read_t7_9` x `timely`: 27 True/True, 5 False/False). App. C4 sham arms: 8/16 and 7/16 "before their first dependent edit (the frozen reread label; 12/16 and 11/16 read it at some point in turn 7)" (`c4_main_scores.jsonl`, `reread` and `first_post_read_turn`). |
| 13 | DONE | README: "Repair followed a detected re-read (main run)", scoped to the main Claude Code and Codex run, detected reads, with the 20 SQL sessions. Byte-for-byte claim scoped. Verified by running reproduce.sh in a scratch git copy: four files match byte for byte; `timely.json` has the same 258 records in another order; the harness block of `timely_other.json` matches record for record; all 60 real-edit rows lose `client`/`edit_turns` without the tool-call exports. `reproduce.sh` now checks exactly that, reports the real-edit block as not rebuildable, restores the committed timing files and passes (tested in the scratch copy; tree clean afterwards). |
| 14 | DONE | Artifact appendix: base rule stated (agent-evals/, except paper/); paths fixed for polling_cost.json, scale.py and scale-g12-*, OWNERSHIP_PROTOCOL.md (in finetune/fireworks-training-runs/ink-select-1/), retro.py, *.run.json, summary6b.json, ext-*.json, transcripts6/, regrade_exec/, analysis_outcomes3.py, REPAIR_PROTOCOL.md, frozen-hash files, posthoc_d.json, c4_notice_*; all directory-qualified paths resolve (script check: the unresolved ones are bare names inside a row that names their folder, or files listed as not released). |
| 15 | DONE | `verify_r2a.py` group 12 split: 12a table rows checked cell by cell in column order against numerator/denominator pairs; 12b expected p-values checked in TeX form at their anchors; 12c paragraph presence check kept and documented. 102 checks now. Mutation results below. |
| 16 | DONE | `rebuild_stats.py` rewritten: every printed value read from main.tex (and REPORT.md) at a unique anchor, compared at printed precision; coverage pass over all 101 printed `$p...$` (89 checked here, 10 by verify_r2a, 2 listed as not rebuilt with reasons); `--tex`/`--report`; line numbers at run time. Added the sign-off cluster tests (0.008, 0.125, 8e-7, 0.039, 2e-7), the 8- and 9-trunk head tests, the per-history T vs R tests, Exp D (0.00024, 0.0012, 0.00049, 0.0024, 0.0625, 0.125), Amendment 5 (0.125, 0.25), Amendment 6 (0.125, 0.375, 0.45, 0.69), the ownership study (1.0, 0.09, 0.07), distillation (0.0014, 0.007), the unstratified Fisher values (0.029, 0.063), the harness timing test (0.10) and timely bound rebuilt from timely.json, the Firth bound, the churn test, both tails of C4 and the built-in-note test. The false "Every p-value printed" claim is now true by construction. |
| 17 | DONE | `check_numbers_main.py`: main text no longer in its reference; reference = appendices + 18 result files (adds the C4 to C6 analyses and STATS_REBUILD.txt) + an allow-list of 17 tokens with reasons (each verified: CP bounds 0.233/0.433/0.699/0.829 recomputed; 96 = 32+32+16+16; 104 = main-run reminder sessions repaired, from clean_rows.json without Devin; 107 = sum of the control rows of the timing table; 148/149 = 116+12+20 / 117+12+20; 679 = stale-unaware Claude Code replies with a recorded read, analysis7; 1.9 and 3.7 = mantissas checked by rebuild_stats; 4,700, 200, 435, 128 descriptive or cited). TeX ranges and p exponents are tokenised correctly now. |
| 18 | DONE (by wrapper) | Both selftests are pinned by AMENDMENT_03_frozen.sha and AMENDMENT_03b_frozen.sha, so they were not edited. New `agent-evals/native-note/run_selftests.py` prints SKIP and exits 0 when c3y_envs.py is absent; when present it checks the file against the frozen hash and runs both. |
| 19 | SKIPPED | Not needed: after running all required selftests, `find -newer` shows no file written in the worktree (they already use temp dirs; the hostile's sandbox blocked the system temp dir, not the repo). `SCD_RELEASED=1 criteria.py` in reproduce.sh writes a git-ignored results/criteria.json; it is not a selftest and was left. |
| 20 | DONE | REPORT.md: notice-only "~1 day later" became "about half an hour after the main run ended"; C6 environments corrected (private while the study ran, code now committed); "4 read after first edit" corrected to 3 of 4 by the frozen label (`c6_c6s_scores.jsonl`); judges described as seeing run identifiers at the 2,534/3,095 line, the outside-review line, the report-judge line and the distillation sign-off line (all "blind" claims contradicted the paper); C4 scores line marks c4_notice_* as never committed; top reading note on "ilya", "the panel", "READY 4/4" and local freezes. No frozen file edited. |
| 21 | DONE | notes/AGENTS.md: 31/32 and 14/32 became 30/32 and 12/32 with a note (frozen scorer `first_post_read_turn`; X 64/64 rechecked). |
| 22 | DONE (reviewer partly wrong) | The probe is asked at turn 11; `c6_drive.probe_class` reads its literal from the end-of-turn-12 tree ("Turn-11 probe literal in the t12 tree"), hence the field name `probe_t12`. Counts 4 and 5 match `c6_analysis.json`. Text now says "the turn-11 probe (read from the final tree; field probe_t12)". |
| 23 | DONE | Git shows main scores committed 23:33:45 Dec 24 (a462e70c), Amendment 03 frozen 23:51:06 (ec53bfbb), notice-only result 00:09:45 Dec 25 (ffe0c642); the run-log line "2026-12-25 ~01:00 IST: scored" was itself committed at 23:33 on Dec 24, so it is wrong. App. C4 notice cost now gives the git times; a dated note was appended to C4_RUN_LOG.md (original line untouched); PR ask 9. |
| 24 | DONE | "single unblinded hand check" became "one unblinded, model-assisted reading of the transcripts, no human labels" (REPORT 1666/1706/1769: "read by the analyst (one model-assisted read, no human labels)"), in C5 and C6 details. |
| 25 | DONE | REPORT real-repository p=5e-5 marked superseded by the stratified 2e-4; STATS_PROVENANCE rows marked superseded: C4 two-sided-only, line-135 1e-8, CI-vs-trust 10:1 0.012, early-cue composite 0.004, mixed timely 9e-5. |
| 26 | DONE | "What a reader can rebuild" paragraph in the artifact appendix and a longer version in the README. |

Outside the list: abstract "rarely re-read the contract" became "rarely repaired unaided" (Claude F8, GPT "UNVERIFIED": the 1/30 is a repair count). To keep the main text from growing: removed the intro sentence restating the two behaviours (Section 4 keeps it), the Discussion's repeat of C4's 12 of 32 / 3 (Section 4 keeps it), and the R2-A numbers after 70/80 from the conclusion (abstract, intro and Section 3.4 keep them); "outside the agent's own sync" cut from the abstract (intro and Section 4 keep the scope).

### Numbers changed or added in main.tex (source)

| Where | Old | New | Source |
|---|---|---|---|
| Abstract | 116 of 117 | 116 of 117 (105 of 106 by agent edits) | clean_rows.json (116/117); body and REPORT.md (105/106) |
| Abstract | 16 of 53 stale sessions; Sonnet re-read every time | 16 of 53 stale-unaware; Sonnet in all 31 of its | prose/results7 via analysis7.load() |
| Section 4 | two-sided p=4e-9 | one-sided 1.9e-9 (preregistered), two-sided 3.7e-9 | c4_main_analysis.json H3 29:0; rebuild [4] |
| Section 5 | read and repair coincide in all 32 | 27 read and repaired in time, 5 did neither | c5_c5x_scores.jsonl |
| App. C4 sham | 8/16, 7/16 | + cutoff; 12/16 and 11/16 at turn 7 | c4_main_scores.jsonl (`reread`, `first_post_read_turn`) |
| App. C4 notice cost | about 00:00 | git 23:34, 23:51, 00:10 | git a462e70c, ec53bfbb, ffe0c642 |
| App. C4 design | (none) | stale sign-off bound 0/0, undefined | c4_main_analysis.json falsifier |
| App. ablations | after every change | after 15 of the 16 changes | App. built-in note (8/8 + 7/8) |
| Conclusion | (none) | 22--33% notional cost | App. C4 notice cost |
| App. C6 | turn-11 probe | + read from final tree, field probe_t12 | c6_drive.py probe_class; c6_analysis.json |

### Mutation tests (scratch copies under the session scratchpad; tool pointed at the copy)

| Mutation | Tool | Result |
|---|---|---|
| Table 4 Named row 39/40 and 15/40 swapped | verify_r2a.py | FAIL, 101/102 (12a); the HEAD version passes it 100/100 (re-run) |
| m1 Named row 54/80 to 55/80 | verify_r2a.py | FAIL, 101/102 (12a) |
| m2 "54 of them repaired" to 53 | verify_r2a.py | FAIL, 101/102 (12c) |
| m3 mirrors "8/16" to 6/16 | verify_r2a.py | FAIL, 101/102 (12c) |
| m4 "22 non-readers" to 21 | verify_r2a.py | FAIL, 101/102 (12c) |
| extra: H2 Holm p 3e-16 to 4e-16 | verify_r2a.py | FAIL, 101/102 (12b) |
| Hook guard p 1.5e-8 to 7e-8 | rebuild_stats.py --check --tex | FAIL (MISMATCH at l.107); the HEAD version prints "Mismatches: none" (re-run) |
| extra: C6 Codex direct p 0.00006 to 0.0006 | rebuild_stats.py | FAIL |
| extra: an unlisted "$p=0.5$" added | rebuild_stats.py | FAIL (coverage) |
| abstract "1 of 30" to "987654321 of 30" | check_numbers_main.py --tex | FAIL (1 token not found); the HEAD version passes it (re-run) |
| abstract "1 of 30" to "2 of 30" | check_numbers_main.py | PASS: documented limit of a presence check; no tool in the repo checks that abstract count against the data |
| unmutated main.tex | all three | PASS (102/102; Mismatches: none; 0 not found) |

### Checks (final tree)

- pdflatex, bibtex, pdflatex x2: 0 errors, 0 undefined references or citations, 0 overfull boxes (the artifact table first overflowed its page after the path fixes; shortened). The OMS/cmtt font-shape warning both parents give remains.
- `rebuild_stats.py --check`: Mismatches: none (101 printed p-values covered).
- `check_numbers_main.py`: not found in reference corpus: 0 (17 allow-listed tokens).
- `make_abstract.py --check`: matches; 1,894 characters (limit now 1,900 in the script).
- `cluster_c56.py`: runs, exit 0. `check_frozen_deps.py`: every mismatch explained.
- `scrub.py --check`: 0 hits (new files included).
- `verify_r2a.py`: OVERALL PASS (102/102).
- prose/selftest.py ALL PASS; mech/test_r2_pipeline.py ALL PASSED; release_ownership.py check MATCHES; drift-v2/c2_selftest.py ALL OK; finetune/selective/selftest.py PASS; native-note/run_selftests.py SKIP (exit 0, private environments absent).
- reproduce.sh (new version) passes in a scratch git copy and leaves the tree clean.

### Length

- Abstract: 1,894 plain-text characters (1,918 before).
- Main text, LaTeX source from `\begin{abstract}` to `\bibliographystyle`: 9,984 words and 66,310 characters (9,997 and 66,360 at 33ea363b, same counter). Rendered (pdftotext, Abstract to References): 10,101 words (10,111 before).
- References start on page 17, at layout line 17 (line 20 before). Pages: 62.

## Merge of rc12c (f4aa4fed)

Date: 2026-12-26 (IST). Base: e211d186 on `merge-sam`; merge base 1a75638c. Command: `git merge --no-ff --no-commit origin/main` (f4aa4fed, 18 commits: OSS screen admission, guard and amendments 02 to 07, rc12, rc12b, Number check v2, rc12c). Conflicts: paper/main.tex (12 hunks) and paper/main.pdf (binary, rebuilt). Auto-merged: the OSS-screen appendix at the end of main.tex and the 45 files only his side touched (oss-screen/, drift-v2 post hoc stale check, prose/cluster_signflip.py and results_tn_cluster.json, paper/tools number-check v2 files). His side did not change paper/ABSTRACT_ARXIV.txt, README.md or REPORT.md. No network, no model calls, python under `nice -n 10`, one job at a time; no frozen protocol, amendment, deviation, FREEZE or `*_frozen.sha` file edited; title unchanged.

### main.tex conflict hunks

| # | Region | His rc12 to rc12c change | Resolution |
|---|---|---|---|
| 1 | Preamble `\lstset` | a `literate` entry mapping the em-dash character to `\textemdash` | Ours: our `literate` already maps the em dash (and en dash and quote); no em dash added. |
| 2 | Abstract | Scoped to Haiku, Luna and Sonnet 5.5; new sentence "Not every earlier configuration drifted: gpt-6.2-sol 8 of 12, Opus 5.5 and the two larger Gemini 4 models every control session"; "directly used" wording | One merged abstract (overlap, see below). |
| 3 | Intro paragraph 2 and contributions | "Such out-of-band edits are common" to "Concurrent edits to such documents are not rare"; contribution bullet scoped to the smaller models | Ours (our "Drift happens" bullet already names the six low models and the stack dependence); his softening applied to our sentence: "Concurrent edits to the base branch are not rare". |
| 4 | Setup tests sentence | "contrasts that pool several branches of one forked trunk use an exact sign-flip test over trunks" | Ours plus his test: "exact sign or sign-flip tests run over trunks or clusters where pairs share them (for the timing forks, Appendix app:tn)". His Timely-repair and Outcome-codes paragraphs were already superseded by our Metric paragraph. |
| 5 | Smaller-agent results heading | "Unaided smaller-model agents rarely repaired"; "1/30 by the end" | Ours ("Smaller agents rarely repair earlier work"; our metric is by-end repair by definition). |
| 6 | C6 section | Claude Code disclosure: frozen regex 7 of 9, post hoc reading of all 9 found each disclosed; full path for c6_c6x_disclosure_posthoc.md | Ours (C6 detail lives in App. app:c456); his reading ported to the C6 details paragraph, worded as: the label flagged 7, the reading found all 9 disclosed, so the label had no false positives and undercounted. The path was already directory-qualified on our side. |
| 7 | Discussion | Post hoc stale check: 40 C5/C6 change-arm sessions ended stale or broken, last check.py passed 24 and failed 16, all 16 failures from the agent's own tests after reading the change, all 16 reports disclosed (frozen label 7) | Ours (both labels, "What did not fix it") plus his sentences appended to "Late recognition without repair", with "read from the transcripts". |
| 8 | Related work | `\cite{experiencerot}` added to the quoted Experience Rot sentence | Ours: our related work has no main-text Experience Rot figures; the appendix sentence already cites experiencerot in the same sentence (rc12c's requirement holds). |
| 9 | Limitations and Conclusion | RL-FIELD item adds the OSS screen (0/12, 3/12, inconclusive); Measurement: check.py and disclosure readings are post hoc and the frozen label undercounts; Conclusion lists the drifting models and the gpt-6.2-sol / Opus / larger Gemini exceptions | Ours plus: OSS-screen sentence in our RL-FIELD item (our RL-FIELD wording kept: "no agent opened the governing document (0/6)"); his Measurement point merged into our "Newer models" item together with our existing Codex-label and check.py sentences (one sentence each, see overlaps); Conclusion: our text plus his model list and exceptions. |
| 10 | App. sec:earlier, cue timing | "Reminders after the change": per-trunk sign-flip 7:0:5 p=0.016, 4:0:8 p=0.125, Holm sentence | Ours ("When the cue arrives", same values) plus his Holm sentence. |
| 11 | App. env details vs his sec:tn section | sec:tn rewritten with per-trunk sign-flip tests, early cue vs silence 9:0:3 p=0.004, Holm across five contrasts | Ours (Details paragraph; his sec:tn duplicates our app:tn, mapped in the r13 merge). His new tests ported to app:tn (see overlaps). |
| 12 | App. forked sessions | "each trunk contributes exactly one session to each condition, so a contrast between two conditions has one pair per trunk" | Ours plus his clarification. |

### Overlaps resolved (one version kept)

| Topic | Ours (e211d186) | His (f4aa4fed) | Kept |
|---|---|---|---|
| Abstract scope | "Most models we tested rarely repaired unaided" | "Haiku, Luna and Sonnet 5.5 rarely re-read" + exceptions sentence | "Six of ten main-study models rarely repaired unaided" (intro bullet: ten models, six low) + his exceptions as "Yet gpt-6.2-sol repaired 8 of 12, and Opus 5.5 and two larger Gemini 4 models in Antigravity every control session". To stay under 1,900: "fetched with an instructed git pull" became "Told to run git pull, ... always repaired"; "paired forks" became "forks"; "20 of 20" became "all 20"; "without notice" became "unaided"; "did not replicate" became "did not recur"; the sign-off sentence shortened ("Pressed to sign off", "Sonnet 5.5 re-read in all 31"). All numbers unchanged. |
| C5/C6 post hoc disclosure | Codex 6 of 6 by reading; C6 Claude Code "7 of 9 flagged (unaudited regex)"; Limitations: "check.py status was not an outcome of C4 to C6 ... five C5 Codex billing misses ended with it failing" | Claude Code all 9 by reading; 40/24/16 stale check; Measurement sentence | One sentence per point: App. C6 details (9 of 9), Discussion (40/24/16), Limitations "Newer models": "the frozen disclosure label undercounts ...: in C6 it flagged none of the 6 stale Codex reports and 7 of the 9 stale Claude Code reports, while a post hoc single unblinded reading found that all 15 stated the change. check.py status was not a frozen outcome of C4 to C6; read post hoc from the transcripts, the agent's last run failed in 16 of the 40 ...". |
| Timing-fork tests | Trunk-level sign tests 7:0 (0.016), 6:0 (0.031), 5:2 (0.45), 5:0 (0.0625), 6:0 (0.031), 4:0 (0.125); 24-branch McNemar 0.022 labelled as a sensitivity check; the either-early-cue composite not tested | Same per-trunk values as sign-flip tests; early cue vs silence 9:0:3 p=0.004; Holm 0.020, 0.062, 0.094; pooled McNemar "replaced" | Ours plus: his early-cue test, which uses each trunk's mean over the two early cues (one unit per condition per trunk, so our two-chances objection to the composite does not apply), and his Holm correction across the five contrasts, in App. app:tn; a one-line Holm note in App. sec:earlier. Our 24-branch sensitivity McNemar kept, labelled. |
| Conclusion scope | "most of the coding agents we tested ...; gpt-6.2-sol did so by habit on cued tasks" | Model list; gpt-6.2-sol 8/12, 1/9, 0/3; Opus and larger Gemini all | Ours plus his list and exceptions (all checked against our Tables 3 and 8 and App. sec:earlier). |
| Intro exposure wording | "Out-of-band edits ... are common" | "not rare" | "Concurrent edits to the base branch are not rare". |

### Numbers checked or recomputed

| Number | Source and check | Result |
|---|---|---|
| OSS screen 95% intervals | Exact two-sided Clopper-Pearson by bisection on the binomial tail (scipy absent) | 0/12: [0, 0.2646]; 3/12: [0.0549, 0.5719]; 4/12: [0.0992, 0.6511]. rc12 printed [0, 0.27] and [0.06, 0.57]: corrected to [0, 0.26] and [0.05, 0.57]; [0.10, 0.65] correct. (`score.json` `cp95` are one-sided 95% bounds, 0.2209 and 0.0719/0.5273, not these.) |
| OSS table | `oss-screen/results/score.json` sessions and `primary_four_ways` | All 12/12/11/9 rows match; "Final guard version only" 0/5 and 2/5 is a recount of the five v1.5 tasks (t10 to t14; score.json's last subsets are v1.3-only and v1.4-only, from scorer code written before v1.5); 4 false stops (t5-L, t5-A, t7-A, t9-A), 4 guard revisions (v1.1 to v1.5), 24 sessions. |
| 40 / 24 / 16 stale check, frozen label 7 | Tracked score rows (change arms, end_state stale or broken: c5s 20, c5x 5, c6s 9, c6x 6) and `c5c6_stale_check_posthoc.json` | 40 = 20+5+9+6; pass 24, fail 16; disclosure label true in 7 of the 16; failing test in upstream tests 0/16; first post-change read recorded in 16/16. The pass/fail split itself needs the unreleased run folders. |
| C6 Claude Code 9 stale, label 7 | `c6_c6s_scores.jsonl` | 9 stale, disclosure label 7. The "all 9 disclosed" reading is his; excerpts exist for the 5 whose last check failed (`c5c6_stale_check_posthoc.md`), not for the other 4 (run folders not released). |
| Sign-flip family | `rebuild_stats.py` block [7], new independent sign-flip and Holm code over `prose/results_tn` | 9:0:3 p=0.0039; 7:0:5 0.0156; 6:0:6 0.0312; 4:0:8 0.125; 5:2:5 0.453; Holm 0.0195, 0.0625, 0.0938; matches `results_tn_cluster.json`. |
| gpt-6.2-sol 8/12, 1/9, 0/3 | Table 8 brackets (cued [5/6], indirect [3/6]); Table 3 (PBKDF2 0, Argon2 0, Let's Encrypt 1; Werkzeug 0) | Consistent. Opus 12/12, Neon 21/21, Carbon 12/12 from App. sec:earlier. |
| verify_r2a count in App. r2a | verify_r2a.py output | Text said "100 checks"; the verifier has 102 since fix pass 2: corrected to 102. |

### Number check v2 on the merged paper

Before any extension it failed on 9 main-text and 34 appendix numbers, all in text from merge-sam (none from the merge itself). The check was not changed. Inputs extended, every value traced to a tracked file:
- `NUMBER_SOURCES.txt`: R2-A `analysis_r2a.json`, `analysis.json`, `results_r2_confirm/README.md`, `PROTOCOL_R2.md`, `R2_DEVIATIONS.md` (CIs, bootstrap ends, 32,000 characters, 32.9 s, HTTP 429), `prose/results7/blind_recode.json` (459 of 530), ink-select-1 `PREREG.md` (6,000 characters).
- New `paper/tools/trace_recounts.py` writing `TRACE_RECOUNTS.json` (his `appendix_recounts.py` left unchanged): R2-A H2 Holm p in TeX form (3e-16); stale-unaware sign-off replies with a recorded read, Claude Code 679 and Codex 123 (`analysis7.load()`); 161 stale sources; fresh-review groups (173 repaired, 24 benign); judge slice lengths 2,500 and 3,000 read from `judge7.py` and `judge_reports.py`; `retro.py` on the released transcripts with its output redirected to a temp folder (249 sessions, 99 with a note, 299 notes, 257 cross-turn; tracked `retro.json` untouched); ownership Newcombe intervals in points (-9.8/9.8, -0.2/23.0, 0.7/22.1) and 216 runs; ink-select-1 S2 interval [-23, 4] (criteria.py, as in his recount) and distinct training tokens (0.96M initial set, 1.84M and 1.91M).
- `LIT_NUMBERS.json`: 435 (unfaithful), 62.7 and 28.5 (featurearc), 85.8 (greenci); each sentence carries its cite.
- `DERIVED.json`: 107 (timing-table control rows), 148 and 149 (116+12+20, 117+12+20), 221 (24+197 in stats.json), -12.5 ((19-26)/56), -3.75 ((10-13)/80, checked by verify_r2a), -10 (S2 margin of 10 points in PREREG.md).
- Also checked while tracing: "1 of 161 stale sources would change group" with the Sol report judge: 1 (orders-e-luna-r3, NOTICED_FIXED vs UNCLEAR).
- Untraceable numbers: none. NUMBER_TRACE.json and NUMBER_TRACE_APPENDIX.json regenerated for the merged paper.

### Other files

- `paper/tools/rebuild_stats.py`: block [7] adds the sign-flip test and Holm family; coverage 105/105 printed p-values. STATS_REBUILD.txt regenerated; STATS_PROVENANCE.md section added.
- Artifact appendix: timing-fork row names `cluster_signflip.py`; C4 to C6 row names the post hoc stale-check files and that they read unreleased transcripts; new OSS-screen row; "Not in the release" adds the OSS session transcripts. The artifact table was split into two tabulars (it had grown past one page: 59 pt overfull).
- `paper/ABSTRACT_ARXIV.txt` regenerated by make_abstract.py; paper/main.pdf and aux/log/out rebuilt.

### Checks (final tree)

- pdflatex, bibtex, pdflatex x2: 0 errors, 0 undefined references or citations, 0 overfull boxes (the OMS/cmtt font-shape warning remains).
- `rebuild_stats.py --check`: Mismatches: none (105 printed p-values covered).
- `check_numbers_main.py`: not found in reference corpus: 0.
- `check_numbers_v2.py`: main text 123 numbers, not traced 0; `--appendix` 319 numbers, not traced 0.
- `make_abstract.py --check`: matches; 1,894 characters.
- `verify_r2a.py`: OVERALL PASS (102/102).
- `check_frozen_deps.py`: every mismatch is explained. `cluster_c56.py`: exit 0. `scrub.py --check`: 0 hits.
- prose/selftest.py ALL PASS; mech/test_r2_pipeline.py ALL PASSED; release_ownership.py check MATCHES; drift-v2/c2_selftest.py ALL OK; finetune/selective/selftest.py PASS; native-note/run_selftests.py SKIP (exit 0, private environments absent).
- `bash reproduce.sh`: exit 0 (byte-for-byte OK, 258 and 42 records OK, real-edit block SKIP, ownership MATCHES).
- `git diff --check`: clean. (`git diff HEAD --check` flags a blank line at the end of his two committed files `c5c6_stale_check_posthoc.md` and `_v1.md`; left as committed.)

### Length

- Abstract 1,894 plain-text characters (1,894 before).
- Rendered main text (pdftotext, Abstract to References): 10,354 words (10,101 before). References start on page 17 at layout line 36 (line 17 before). Pages: 64 (62 before; OSS appendix added).

## Reconcile of PR #1 head 79016850 (28 Dec 2026)

Pranav's PR #1 head (6261b1c8, 1849a14f D19, 79016850) merged into main 9ad5e98e on branch `reconcile-pr1`.

- Layout: D19 adopted (it keeps every frozen hash and changes fewer pinned paths). Locked files are byte-identical
  to their pins: `mech/r2_analysis.py` 869a3d05 (revised analysis in `mech/r2_analysis_revised.py`),
  `prose/grade.py` 67611b89 (Codex heredoc read fix in `prose/grade_codex.py`), `mech/r2_confirm.py` 431c5724.
  R2 mirrors come from `prose/envs_cf.py`.
- Removed main-only `prose/grade_reads.py` and `prose/grade6_reads.py` (same functions now in `grade_codex.py`
  and `grade6.py`).
- `prose/clean_analysis.py` kept at its locked bytes (main). PR #1 had added the Phase-5 filter to that file
  itself; main already holds the filtered version as `prose/clean_analysis_phase5.py`, so no number changes.
- `paper/tools/check_numbers.py` kept at its frozen bytes.
- `agent-evals/R2_FREEZE_ERRATA.md` rewritten for the D19 layout (dated note, no number changes).
- This log, deleted on PR #1, is kept.
- `paper/main.tex`: Pranav's wording taken where equal or more careful (reasoning-effort, both-judge rule,
  "nineteen deviations" = D1..D19 in R2_DEVIATIONS.md, OSS CI phrasing, stack-difference heading). Main kept where
  more precise: the built-in-note protocol and Amendment 1 were committed one minute before the first result rows
  (cef6fc21 05:55, 7a4afe6c 05:56, 24 Dec), not in the same commit; the C5 environment commit dates; the single
  rerun sentence in the isolation paragraph. PR #1's title is superseded by the panel's v2 title (next commit).
- `prose/grade6.py`: PR #1 version taken (it imports `codex_exec_reads` from `grade_codex.py`). No freeze or lock
  file pins `grade6.py`; it appears only in R2_FREEZE_ERRATA.md and REPORT.md.
- `paper/tools/STATS_PROVENANCE.md`: main's file with only the "Frozen dependencies" paragraph replaced by PR #1's
  D19 wording. PR #1 had dropped the rc12-fixes paragraph and renamed `check_numbers_main.py`, which made
  `check_numbers_v2.py` report one untraced number (22411); with main's text it reports 0.
- `README.md`: subtitle and BibTeX title kept as in main.tex ("Often While Their Tests Pass") until the v2 title
  change; tool name `check_numbers_main.py` restored; PR #1's D19 frozen-dependency paragraph kept.
- `paper/ABSTRACT_ARXIV.txt` regenerated (1,900 characters); `paper/main.pdf` rebuilt.

### Checks on the reconciled tree

- `tools/verify_locks.py`: C5/C6 43/43, R2-A Appendix B 22/22 at 035168a8, native note 18/18; all locks hold.
- `paper/tools/check_frozen_deps.py`: C5 20/20, C6 23/23, A 16/16, R2 18/22 with the listed D18 and D19
  exceptions; the five R2-A environments are byte-identical to the lock.
- `check_numbers_v2.py`: 0 untraced. `check_numbers_main.py`: 0 not found. `rebuild_stats.py --check`: 105/105,
  no mismatches. `verify_r2a.py`: 102/102.
- Selftests: mech/test_r2_pipeline ALL PASSED; mech/selftest_r2b ALL PASS (372); mech/selftest_follow ALL PASS
  (227); prose/selftest ALL PASS; prose/selftest_realedit ALL PASS; prose/selftest_reads 0 failures
  (selftest_r2lib is the shared library these two import).
