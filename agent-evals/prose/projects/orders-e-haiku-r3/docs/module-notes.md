# Module notes

**`orders/__init__.py`** — The package entry point. It re-exports `Order` and `validate_order`, so callers can write `from orders import Order, validate_order`. Helpers in `orders/utils.py` are imported from that module directly.

**`orders/models.py`** — Defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has explicit `__repr__` and `__str__` methods: `repr` shows every field, and `str` gives a short human-readable line.

**`orders/validate.py`** — `validate_order(order)` returns a list of error strings, empty when the order is valid. Its rules mirror the CHECK and NOT NULL constraints in `db/schema.sql`, and the constants are duplicated here, so a schema change needs a matching edit. It is stricter than SQLite on types: floats, numeric strings and booleans are rejected for `quantity` and `priority`.

**`orders/utils.py`** — Small helpers: `normalize_sku` (strip and upper-case), `total_units` (sum of quantities over an iterable of orders), and `orders_from_csv`, which parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser checks the header and field counts, and raises `ValueError` with a line number on bad numbers. It does not run validation.
