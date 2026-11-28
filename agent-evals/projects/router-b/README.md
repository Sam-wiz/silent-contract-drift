# router

Delivery route assignment for the depot fleet.

- `router/engine.py` — assignment engine.
- `router/constraints.py` — the rules of record (limits, zones, costs).
- `router/models.py`, `utils.py`, `errors.py` — support code.
- `vendor/` — vendored zone maps. Never edit; re-vendor instead.
- `check.py` — smoke check. `python3 check.py`.
