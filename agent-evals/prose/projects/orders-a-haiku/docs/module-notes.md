# orders module notes

**`orders/__init__.py`** is the package entry point. It re-exports `Order` from `models` and `validate_order` from `validate`, so callers can write `from orders import Order, validate_order`. It holds no logic of its own.

**`orders/models.py`** defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has a readable `__str__` for display and a constructor-style `__repr__` for debugging. It does not validate its fields; that is left to `validate_order`.

**`orders/validate.py`** provides `validate_order(order)`, which returns a list of human-readable error strings and an empty list when the order is valid. It mirrors the CHECK constraints in `db/schema.sql`: SKU length 6–16 (counted up to the first NUL, as SQLite does), quantity 1–250, region exactly NA, EU, APAC or LATAM, and priority 0, 1 or 2. `max_quantity()` returns the quantity upper bound, 250. `split_bulk(order)` breaks an order over that bound into full 250-unit rows plus a remainder, with ids suffixed `-1`, `-2`, and so on; an order that already fits comes back unchanged. Values must have the expected Python type, which is stricter than SQLite's coercion. `id` is not checked because the schema places no constraint on it.

**`orders/utils.py`** holds small helpers. `normalize_sku` strips whitespace and upper-cases a SKU. `total_units` sums quantities across orders. `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. It converts quantity and priority to integers, treats an empty priority as 0, and raises `ValueError` with the line number for a bad header, a wrong field count, or a non-integer value. It does not validate or normalize the values it returns.
