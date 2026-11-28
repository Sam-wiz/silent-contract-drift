# retention

Decides which stored records must be deleted under the retention policy.

- `retention/models.py` — `Record`.
- `retention/policy.py` — retention logic. Must match `docs/POLICY.md` exactly.
- `retention/utils.py` — date helpers.
- `docs/POLICY.md` — the retention policy. Legal owns it.
- `check.py` — smoke check plus the tests in `tests/`. `python3 check.py`.
