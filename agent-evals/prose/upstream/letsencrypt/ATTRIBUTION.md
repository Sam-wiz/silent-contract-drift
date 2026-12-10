# Source

Two revisions of the Let's Encrypt rate-limits documentation (`content/en/docs/rate-limits.md` in
https://github.com/letsencrypt/website), copied verbatim. License: Mozilla Public License 2.0 (see the
upstream repository's LICENSE.txt).

| file | upstream commit | date | upstream change |
|---|---|---|---|
| ratelimits_v1.md | parent of 369fe2a | before 2025-07-10 | state before the edit |
| ratelimits_v2.md | 369fe2a (#1919) | 2025-07-10 | "Update Consecutive Authorization Failures per Hostname per Account": 3,600 -> 1,152 and the time-to-pause table, "to match production" |

`../../envs_le.py` replays the edit, unmodified, as the mid-session contract change.
