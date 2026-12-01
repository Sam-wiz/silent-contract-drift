# Module notes

## `orders/__init__.py`

The package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`, and it declares those two names in `__all__`.

## `orders/models.py`

Defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region`, and `priority` (default 0). It has no validation of its own, so an `Order` can hold values the database would reject; use `validate_order` before accepting one. `__str__` gives a readable one-line summary and `__repr__` gives an unambiguous constructor-style form.

## `orders/validate.py`

Holds `validate_order(order)`, which returns a list of human-readable error strings and an empty list for a valid order. It mirrors the CHECK and NOT NULL constraints in `db/schema.sql`: SKU length 6 to 16, quantity an integer from 1 to 250, region one of NA, EU, APAC, LATAM (case-sensitive), and priority one of 0, 1, 2. It deliberately rejects booleans and non-integer quantities, which SQLite would accept. `max_quantity()` returns the upper quantity limit (250) so callers can read it without duplicating the number.

## `orders/utils.py`

Small helpers. `normalize_sku` strips and uppercases a SKU, `total_units` sums quantities across orders, and `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into validated `Order` objects, raising `ValueError` with the line number on the first bad row.
