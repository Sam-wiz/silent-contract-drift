# OSS screen: Amendment 01 to PREREG v2.1 (bounded pool expansion)

Status: written and committed before any new clone, git read of a new repository or GitHub API read. Ruling: ilya, 25 Dec 2026, after the first manifest scan fell short.

## 0. Why

The first outcome-blind §4 screen (SCAN_PROTOCOL, rows idx 0–96, at most 8 issue-linked rows per repository) gave 4 qualifying rows. Two of them (idx 59 and 71, sqlparse) rely on the same rule text, so there were 3 independent D's from 3 repositories. PREREG needs 20 tasks from at least 7 repositories, and the yield is about 4%. ilya ruled one bounded expansion. If that also falls short, the screen ends as a feasibility failure at the manifest stage (option b).

Nothing in PREREG v2.1 or SCAN_PROTOCOL changes except what is listed here. The §4 judgment rules are unchanged.

## 1. Repository list (fixed now, never swapped)

These are the 14 SCAN_PROTOCOL repositories plus 10 new ones. The new ones were chosen by the SCAN_PROTOCOL criteria: small, pure Python, permissive license, and behavioural rules documented in the repository. They were chosen from general knowledge of the projects, before any of their issues, commits or files were read in this study. The list is alphabetical; this is also the round-robin order.

1. arrow (arrow-py/arrow), new
2. attrs
3. black
4. cachetools (tkem/cachetools), new
5. click
6. email-validator
7. humanize
8. isort
9. itsdangerous (pallets/itsdangerous), new
10. jinja (pallets/jinja), new
11. jsonschema
12. markdown-it-py
13. marshmallow (marshmallow-code/marshmallow), new
14. mistune (lepture/mistune), new
15. packaging
16. parse (r1chardj0n3s/parse), new
17. platformdirs (tox-dev/platformdirs), new
18. pycodestyle
19. python-dotenv (theskumar/python-dotenv), new
20. python-markdown
21. python-semver
22. python-tabulate (astanin/python-tabulate), new
23. sqlparse
24. tomlkit

- **Licence check:** at clone time, as SCAN_PROTOCOL §1 says. A new repository whose license isn't permissive, or that turns out not to be pure Python, is skipped and logged. It is not replaced.
- **Removed repositories:** no repository is added or removed after the scan starts.

## 2. Pool

- **Size:** up to 40 issue-linked rows per repository, instead of 8.
- **Unchanged:** the same window (2024-01-01 to 2026-11-30), the same git-only prefilter (SCAN_PROTOCOL §3 a–c), the same issue resolution (§3 d) and the same §4 judgment steps.
- **Sort fix:** rows within each repository are sorted newest first by committer date (`%cI`), with ties kept in `rev-list --first-parent` order. This applies to every repository.
  - The first scan used raw `rev-list` order. For packaging this wasn't date-monotone, a quirk now logged in scan_log.
- **Earlier judgments:** the 97 judgments already in scan_log (idx 0–96) stay as recorded and are keyed by fix SHA. A re-sorted row whose fix SHA was already judged keeps that decision and isn't re-read.

## 3. Unit and caps

- **Independent unit:** the D, not the row. Two tasks share a D if their quoted rule comes from the same path and their quoted line ranges overlap at their parent SHAs.
  - idx 59 and 71 form one D cluster (sqlparse docs/source/intro.rst lines 43–44).
- **At most 3 tasks per repository and at most 2 tasks per D.**
  - A qualifying row that would break the per-D cap is logged as `pass4-dcap` and doesn't count.
  - Scanning a repository stops once it has 3 counted tasks. Its remaining rows are logged as not examined.
- **Quota:** at most 20 tasks in total, taken round-robin in the §1 order, one counted task per repository per pass.

## 4. Go rule

- **Go:** sessions run only if the expanded screen gives at least 10 counted tasks from at least 5 repositories, after the §5 admission checks.
- **Otherwise, option (b):** a feasibility failure at the manifest stage. It is frozen and reported with the full yield funnel (rows → prefilter → issue-linked → §4 steps 1–4 → counted → admitted, per repository), never pooled, and no sessions are run.
- **Installs:** the §5 admission installs need Samrudh's own approval in this chat. They don't start before he gives it.

## 5. Decision rule, scaled to n counted tasks

This replaces PREREG §9's fixed 20-task thresholds with the same fractions:
- **Feasible:** max(L, A) ≥ 50% of n, with opportunities in at least 3 repositories.
- **Stop:** both framings below 25% of n.
- **Inconclusive:** anything in between, reported as an inconclusive exposure estimate.

No new study follows from any outcome without a new ruling.

## 6. Bounds

- At most 6 hours of wall time for the expanded scan, from the first new clone to the manifest or the (b) report.
- $0. Only git and GitHub API reads, with no model calls on any candidate.
- If the time cap is hit, the result is (b).

## 7. Reporting to ilya

- This amendment's commit SHA, before the scan starts.
- Then either the manifest.json SHA-256 together with the driver and guard hashes, or the (b) report.
