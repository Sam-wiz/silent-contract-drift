# Module notes

**`orders/__init__.py`** is the package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`, and it defines `__all__` to list exactly those two names.

**`orders/models.py`** holds `Order`, a dataclass with `id`, `sku`, `quantity`, `region`, and `priority` (default 0). It has a human-readable `__str__` and an unambiguous `__repr__` that shows each field with `!r` quoting.

**`orders/validate.py`** provides `validate_order(order)`, which returns a list of error strings (empty when valid). It must accept exactly what `db/schema.sql` accepts, so it does not hard-code SQLite's type rules. Each value is stored in a scratch in-memory column with the schema's declared type, and the checks run on what SQLite kept. The bounds (SKU length 6–16, quantity 1–250, regions NA/EU/APAC/LATAM, priorities 0–2) are copied from the schema, and `tests/test_smoke.py` cross-checks the result against the real schema. `max_quantity()` returns the upper quantity bound (250). `id` is not checked because the schema has no constraint on it.

**`orders/utils.py`** contains small helpers: `normalize_sku` (strip and upper-case), `total_units` (sum of quantities), and `orders_from_csv`, which parses CSV text with the exact header `id,sku,quantity,region,priority` into `Order` objects. It raises `ValueError` with the line number for a bad header, a wrong column count, or a non-integer quantity or priority. It does not call `validate_order`.
