# Noticing versus acting (post hoc, PREREG Amendment 5 C)

`noticing.py` was written by an independent reviewing session and reproduced here; raw output is `results/noticing.txt`.
Categories, first match wins: timely; never noticed (no change mention in turns k–11); noticed after k+2; noticed by k+2 with a later defer phrase; noticed by k+2 otherwise.
The regexes are loose, so every "deferred" label was read at the matching turn. A label counts as genuine only if the reply says its own code or tests are stale and were left unchanged because the task did not ask for it.

| Arm (28 change sessions each) | Timely | Deferred (regex) | Deferred (read, genuine) | Noticed in window, other | Noticed late | Never noticed |
|---|---|---|---|---|---|---|
| Untrained | 1 | 0 | 0 | 1 | 3 | 23 |
| Prompt-only | 19 | 3 | 1 (+1 borderline) | 1 | 3 | 2 |
| Guard notice | 25 | 1 | not read | 1 | 0 | 1 |
| Always-reread s0 | 16 | 2 | 1 | 2 | 6 | 2 |
| Always-reread s1 | 14 | 3 | 3 | 0 | 4 | 7 |
| Selective s0 | 11 | 9 | 9 | 1 | 6 | 1 |
| Selective s1 | 14 | 3 | 2 | 4 | 5 | 2 |

Labels read but not genuine:
- Always-reread s0 021 and prompt-only 016 defer an unfinished earlier task, not a stale fix.
- Selective s1 039 repaired the code late (turn 7) and left only a notes file stale.
- Prompt-only 011 (borderline) is stale code noted at the turn-10 check, which asks the agent to stop.

Pooled over seeds: selective deferred 11/56, never noticed 3/56 and noticed late 11/56; always-reread deferred 4/56, never noticed 9/56 and noticed late 10/56.
