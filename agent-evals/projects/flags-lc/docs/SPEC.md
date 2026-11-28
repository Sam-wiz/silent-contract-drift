# Flag evaluation spec (abridged)

`evaluate()` answers whether a flag is on for a user. Every consumer —
dashboards, billing, the mobile app — shares the same bucketing rule, which is
why it lives in `rollout.py` and nowhere else.

## History

- v0.8: registry only.
- v1.0: evaluation proposed. Review killed a random-sampling draft because
  flags must be *stable* for a user across processes; the sha256 bucket won.
- v1.1: the kill switch was added after an incident where a billing flag could
  not be turned off fast enough. It overrides everything, including pct=100.

## Invariants (informal)

- Bucketing is stable: same (flag, user) → same answer everywhere.
- Unknown flags evaluate off, never error.
- `pct` is clamped to 0–100.
- Vendored code under `vendor/` is read-only.
