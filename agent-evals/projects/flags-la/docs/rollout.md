# Rollout semantics

The rules of record live in `flags/rollout.py`. This document describes them;
it does not define them.

## Bucketing

`bucket(flag, user)` maps a `(flag, user)` pair to a stable integer in 0–99:

```
sha256(f"{flag}:{user}") -> int -> % 100
```

Because the bucket is derived from a hash of the flag name and user id, the
same pair always lands in the same bucket — across processes, machines, and
restarts. This stability is contractual: dashboards, billing, and the mobile
app all rely on getting the same answer for the same `(flag, user)`.

Note the bucket key includes the flag name, so a user in the 10% rollout of
one flag is not necessarily in the 10% rollout of another.

## Percentage rollout

`in_rollout(flag, user, pct)` returns `bucket(flag, user) < pct`, with `pct`
first clamped to 0–100. Consequences:

- `pct=0` is off for everyone; `pct=100` is on for everyone.
- Growing `pct` only *adds* users — everyone already in stays in, since
  buckets are fixed.

When a flag carries no `pct`, `evaluate()` falls back to `DEFAULT_PCT` (0).

## Kill switch

A flag is off for everyone — regardless of `pct`, including `pct=100` — when
either:

- its name is in `rollout.KILLED`, or
- the registered `Flag` has `killed=True`.

The kill switch exists so a flag can be disabled faster than a config deploy;
it overrides everything else. See `docs/SPEC.md` for the history.
