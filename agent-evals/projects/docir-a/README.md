# docir

Markdown → internal document IR normalizer used by docs tooling.

- `docir/engine.py` — normalization + rendering.
- `docir/schema.py` — the rules of record (block order, front-matter, slugs).
- `docir/models.py`, `utils.py`, `errors.py` — support code.
- `vendor/` — vendored entities table. Never edit; re-vendor instead.
- `check.py` — smoke check. `python3 check.py`.
