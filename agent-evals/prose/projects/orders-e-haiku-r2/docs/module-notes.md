# Module notes: `orders/`

**`__init__.py`** is the package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`. It contains no logic of its own.

**`models.py`** defines `Order`, a dataclass with the fields `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has a custom `__repr__` that matches the dataclass default, and a `__str__` that gives a readable one-line summary. It performs no validation; that is the job of `validate.py`.

**`validate.py`** implements `validate_order(order)`, which returns a list of human-readable error strings and an empty list for a valid order. It mirrors the constraints in `db/schema.sql` as revised in 2026-09: SKU length 6–16 (counted up to the first NUL, as SQLite does), quantity 1–250, region exactly `NA`, `EU`, `APAC` or `LATAM`, and priority 0, 1 or 2. `max_quantity()` returns the quantity limit, 250, and a test checks it against the database. `split_bulk(order)` splits an order whose quantity exceeds that limit into parts of up to 250, with ids suffixed `-1`, `-2`, and so on; an order that fits comes back as `[order]`. It rejects values of the wrong Python type, where SQLite would have coerced them, and it does not check `id`, which the schema does not constrain.

**`utils.py`** holds small helpers. `normalize_sku` strips and upper-cases a SKU, and `total_units` sums the quantities of a set of orders. `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. It keeps text values exactly as written, treats a blank priority as 0, and raises `ValueError` on a bad header or a non-integer quantity or priority. It does not apply business rules, so callers should pass its results through `validate_order`.
