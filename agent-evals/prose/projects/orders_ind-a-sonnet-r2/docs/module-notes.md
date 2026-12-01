# Module notes

## `orders/__init__.py`
Package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`. The helpers in `orders/utils.py` are not re-exported and must be imported from `orders.utils`.

## `orders/models.py`
Defines the `Order` dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It holds data only and does no validation. It has explicit `__repr__` (the same output the dataclass would generate) and `__str__` (a one-line human-readable summary) methods.

## `orders/validate.py`
`validate_order(order)` returns a list of error strings, one per failing field, and an empty list when the order is acceptable. It mirrors the CHECK constraints in `db/schema.sql`, which the data team owns and which is the source of truth: `sku` 6-16 characters, `quantity` 1-250, `region` in NA/EU/APAC/LATAM, `priority` in 0/1/2. It applies no normalization. It is slightly stricter than SQLite on types: `quantity` and `priority` must be real ints (not bools, floats or numeric strings) and `id` must be a string. If the schema changes, update the constants at the top of this module.

## `orders/utils.py`
Small helpers. `normalize_sku` strips whitespace and upper-cases a SKU; `validate_order` does not call it, so normalize first if that is wanted. `total_units` sums `quantity` over orders. `orders_from_csv` parses CSV text with header `id,sku,quantity,region,priority` into `Order` objects, treating a blank priority as 0. It raises `ValueError` on a wrong header or a non-integer quantity or priority, and it does not validate against the schema.
