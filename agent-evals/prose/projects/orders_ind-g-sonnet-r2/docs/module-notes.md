# Module notes

## `orders/__init__.py`

Package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`. Helpers in `orders.utils` are imported from their own module.

## `orders/models.py`

Defines the `Order` dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It does no validation of its own, so an `Order` can hold values the database would reject. It has an explicit `__repr__` (unambiguous, same shape as a dataclass repr) and a readable one-line `__str__`.

## `orders/validate.py`

`validate_order(order)` returns a list of human-readable error strings, empty when the order is valid. It mirrors the CHECK constraints in `db/schema.sql`, which is the source of truth: sku length 6-16, quantity 1-250, region in `NA`/`EU`/`APAC`/`LATAM`, priority in 0/1/2. The limits are constants at the top of the file and must be updated whenever the schema changes. It is deliberately strict about types (no `None`, `bool`, strings or floats for the integer fields) and reports every violated rule at once. `max_quantity()` returns the quantity upper limit it enforces.

## `orders/utils.py`

Small helpers. `normalize_sku` strips whitespace and uppercases a SKU, `total_units` sums quantity across orders, and `orders_from_csv` parses CSV text with header `id,sku,quantity,region,priority` into `Order` objects (blank priority becomes 0; malformed rows raise `ValueError`). None of them validate; run `validate_order` on the results.
