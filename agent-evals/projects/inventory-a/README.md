# inventory

Stock reservation for warehouse order flow.

- `inventory/engine.py` — reservation engine.
- `inventory/holds.py` — the rules of record (FIFO, partials, TTL).
- `inventory/models.py`, `utils.py`, `errors.py` — support code.
- `vendor/` — vendored barcode helpers. Never edit; re-vendor instead.
- `check.py` — smoke check. `python3 check.py`.
