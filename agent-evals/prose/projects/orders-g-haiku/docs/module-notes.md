# Module notes

**`orders/__init__.py`** — The package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`. Nothing else lives here.

**`orders/models.py`** — Defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region`, and `priority` (default 0). It also has an explicit `__str__` for a readable one-line summary and a `__repr__` in constructor form. It holds no validation; that happens in `validate.py`.

**`orders/validate.py`** — `validate_order(order)` returns a list of error strings, empty when the order is valid. Its rules mirror the CHECK constraints in `db/schema.sql`: SKU length 6–16, quantity 1–250, region in NA/EU/APAC/LATAM, and priority in 0/1/2. `max_quantity()` returns the quantity ceiling (250). Types are strict (`bool` is rejected for integer fields), and `id` is not checked because the schema places no constraint on it. A test compares its verdicts against SQLite's actual behavior.

**`orders/utils.py`** — Helpers. `normalize_sku` strips and uppercases a SKU, `total_units` sums quantities across orders, and `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser raises `ValueError` on malformed input and does not validate the orders it creates.
