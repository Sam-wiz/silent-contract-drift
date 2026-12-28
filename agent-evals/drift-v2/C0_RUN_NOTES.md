# C0 run notes

## 2026-12-27: tier B attempt 1 interrupted

- Attempt 1 of `c0_mine.py mine --tier B` died in the 27 Dec battery reboot after 43 repos, with no outputs and no exit code.
  Its log was last written 05:06 IST; the last repo listed is coderamp-labs/gitingest. The log is kept unchanged as
  `~/drift-evals/c0-mining/mine-B.attempt1.log` (sha256 prefix 7bd66572a85fbddb), outside the repo.
- c0_mine writes candidates only at the end, so tier B produced nothing. Tier-A outputs and rubric decisions are unaffected.
- Cache check (read-only): `clone_check` deletes any existing clone directory and clones again (c0_mine.py lines 692-702),
  so the restart re-clones every tier-B repo; the 1.3 GB cache is not reused for tier B.
- Restart approved by ilya (local CPU, $0) as attempt 2: the same frozen command, no flag or code changes, run detached.
  A restart does not change any tier-B decision rule; attempt 2 is the first complete tier-B result.

## 2026-12-27: tier B attempt 2 complete

- Attempt 2 exited 0 at 12:10 IST after 77 repos (log `~/drift-evals/c0-mining/mine-B.log`, 77 lines; it spent about
  40 minutes on repo 44 with git child processes still spawning, so this was slow mining, not a hang).
- Outputs: `c0/repos-B.json` (77 repos) and `c0/candidates-B.jsonl` (8,259 M1 candidates). First failing stage:
  M3 7,997, M5 139, M7 61, M6 19, M4 11; 32 reach the rubric.
- Next: author rubric on the 32, then ilya's seeded 20% spot-check, then `finalize`.

## 2026-12-27: tier-B rubric and finalize

- Author rubric on the 32 tier-B candidates (same reason codes and tier-A precedents): 26 sqlmodel tutorial
  renames R1, one sqlmodel example string R1, two ragas README sample outputs R1, ragas metric rename R6
  (only test is an LLM-API benchmark), instructor example usage R1, pyodide lockfile rename KEEP.
- `finalize`: 11 events from 8 repositories (tier A 10, tier B 1), types T1 (9) and T2 (2); strict 8 of 11.
- Go rule: events >= 10 PASS, repos >= 8 PASS, types >= 3 FAIL. **Provisional NO-GO** on type coverage.
- Pending: ilya's seeded spot-check (`c0/spot_sample.json`, seed C0-spot-2026-12-27: 4 KEEP, 110 REJECT).
  Two T4 candidates reached the rubric: opensre f2b76487 was rejected (R3), and google/artemis 2fea9865 was
  KEPT but removed by the frozen M9 cap (newest 2 events per repo; artemis already has 2 T1 events).
  So the third type was lost to the per-repo cap, not the rubric. M9 is frozen and is not changed here.
- Per the protocol, a NO-GO means C0 reports the funnel and C stops; C1 is not designed or installed.

## 2026-12-27: spot-check and verdict

- ilya's seeded spot-check (seed C0-spot-2026-12-27) checked all 4 KEEP decisions, one item from each of the
  12 REJECT groups and 4 random instructor items against `candidates.jsonl`. Disagreements: 0/4 on KEEP and
  0/110 on REJECT decisions, well under the 1-in-5 re-review trigger. The rubric passes; no re-review.
- Two notes refined, with the decision and code unchanged (rows appended to `c0/rubric.jsonl`; last row wins):
  agent-lightning f0546ca6 :42/:44 (R1) now also records that the implementation change is example code
  only, although the test asserts the new span name; ms-swift 67ae6076 :353/:356/:370 (R4) now records
  "also R1" (the spec literal is a type hint in a pluginization example). `finalize` was rerun: events,
  funnel and candidates are byte-identical; only the notes in `spot_sample.json` changed.
- **Verdict: NO-GO.** Per the protocol, C stops: no C1 design and no installs. M9 is not changed; changing a
  frozen cap after seeing that it removed the only third type would be outcome-driven.
- Facts recorded:
  - Near-miss: the T4 candidate google/artemis 2fea9865 was KEPT by the rubric and then removed by the
    frozen M9 cap (newest 2 events per repo).
  - Yield: 11 events out of 22,411 M1 candidates (tier A 14,152, tier B 8,259) from 157 mined repositories
    (80 tier A, 77 tier B; 70 produced at least one M1 candidate).
- A redesign (fresh pool, new type rule) would be a new study, C0b. It is not drafted here.

## 2026-12-28: candidates.jsonl kept local
- `c0/candidates.jsonl` (all 22,411 M1 candidates, 18.9 MB) is not in the public repository: it quotes
  spec text from mined public repositories, including third-party email addresses. It stays local and
  gitignored; sha256 a5065d8e293dccf9a57a106646e68c7bd075c2f123d6435d7803d73ba924c37c.
- FUNNEL.md, events.json, rubric.jsonl and spot_sample.json carry every number the paper cites.
