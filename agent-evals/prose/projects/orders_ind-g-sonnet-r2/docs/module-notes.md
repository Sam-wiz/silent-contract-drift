# Module notes

## `orders/__init__.py`

Package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`. Everything else (the helpers in `utils`) is imported from its own module.

## `orders/models.py`

Defines the `Order` dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It holds data only and does no validation. It has an explicit `__repr__` that matches the dataclass default and a human-readable `__str__` such as `Order o1: 2 x ABC123 [EU, priority 1]`.

## `orders/validate.py`

Holds `validate_order(order)` and `max_quantity()` (the per-row quantity limit it enforces). `validate_order` returns a list of error strings (empty when the order is valid). It mirrors the CHECK constraints in `db/schema.sql`, which the data team owns: SKU length 6–16, quantity 1–250, region `NA`/`EU`/`APAC`/`LATAM`, priority 0/1/2, and no nulls. Values are checked exactly as given, with no stripping or case folding, and booleans are rejected for the integer fields. If the schema changes, update the constants at the top of this file to match.

## `orders/utils.py`

Small helpers. `normalize_sku` strips whitespace and uppercases a SKU, and `total_units` sums the quantities of some orders. `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. It converts quantity and priority to ints, treats an empty priority as 0, and raises `ValueError` on a bad header or malformed row. It does not validate the orders it returns, so run `validate_order` on each one.
