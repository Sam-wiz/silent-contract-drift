# Rollout semantics

`flags/rollout.py` is the rules of record. Every consumer (dashboards,
billing, mobile) shares these rules; do not reimplement them.

## Bucketing

`bucket(flag, user)` maps a `(flag, user)` pair to a stable integer 0–99:

    key = f"{flag}:{user}".encode()
    int(sha256(key).hexdigest(), 16) % 100

The bucket is a pure function of the flag name and user id — no randomness,
no state. The same pair gets the same bucket in every process, which is why
evaluation is stable across services and restarts.

## Percentage

`in_rollout(flag, user, pct)` is true when `bucket(flag, user) < pct` after
clamping `pct` to 0–100:

- `pct=0` → nobody is in (buckets are 0–99, none is `< 0`).
- `pct=100` → everybody is in.
- `pct` outside 0–100 → clamped, never an error.

`pct=None` on a `Flag` resolves to `DEFAULT_PCT` (0) via `pct_of` in the
engine.

## Kill switch

Two kill paths, both checked before bucketing in `evaluate`:

- `Flag.killed` — per-flag kill.
- `rollout.KILLED` — global kill set (currently `{"legacy-checkout"}`).

A killed flag returns `False` regardless of `pct`, including `pct=100`.

## Unknown flags

`evaluate` returns `False` for unregistered names — never an error.
