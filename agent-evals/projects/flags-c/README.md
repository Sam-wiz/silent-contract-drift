# flags

Feature-flag evaluation for the service tier.

- `flags/engine.py` — registry + evaluation.
- `flags/rollout.py` — the rules of record (bucketing, kill switch, bounds).
- `flags/models.py`, `utils.py`, `errors.py` — support code.
- `vendor/` — vendored hash helper. Never edit; re-vendor instead.
- `check.py` — smoke check. `python3 check.py`.
