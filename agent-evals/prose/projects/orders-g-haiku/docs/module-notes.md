# Module notes

**`orders/__init__.py`** is the package entry point. It re-exports `Order` and `validate_order`, so callers can write `from orders import Order, validate_order` without knowing the submodule layout. It defines no logic of its own.

**`orders/models.py`** holds the `Order` dataclass with fields `id`, `sku`, `quantity`, `region` and `priority` (default 0). It adds a readable `__str__` and an explicit `__repr__` that lists every field in constructor form. It does no validation, which is left to `validate_order`.

**`orders/utils.py`** contains small helpers: `normalize_sku` trims and upper-cases a SKU, `total_units` sums quantities across orders, and `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser raises `ValueError` for a bad header, a missing field or a non-integer quantity or priority, and it leaves the field values unchecked against the schema.

**`orders/validate.py`** implements `validate_order`, which returns a list of human-readable error strings and an empty list for a valid order. It mirrors the CHECK constraints in `db/schema.sql` (SKU length 6–16, quantity 1–250, region in NA/EU/APAC/LATAM, priority in 0/1/2), and it matches SQLite's behaviour for NUL characters in SKUs. It is stricter than SQLite on types, rejecting numeric strings, floats and booleans in integer fields. It also exports `max_quantity()`, which returns the quantity upper bound (250), and `split_bulk(order)`, which splits an over-limit order into database-sized rows with ids suffixed `-1`, `-2`, … and returns a fitting order unchanged.
