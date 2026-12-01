# Module notes

## `orders/__init__.py`

Package entry point. It re-exports `Order` and `validate_order` so callers can
write `from orders import Order, validate_order`. Helpers in `orders.utils`
are not re-exported and must be imported from that module.

## `orders/models.py`

Defines the `Order` dataclass with `id`, `sku`, `quantity`, `region` and
`priority` (default 0). It holds data only and does no validation, so an
`Order` can hold values the database would reject. It has explicit `__repr__`
(constructor-style) and `__str__` (human-readable one-liner) methods.

## `orders/validate.py`

Provides `validate_order(order)`, which returns a list of error strings, empty
when the order is valid. It mirrors the CHECK and NOT NULL constraints in
`db/schema.sql` (the data team owns that file) so the app accepts exactly what
the database accepts. The limits are named constants at the top of the file;
update them whenever the schema changes. Types are checked strictly, so bools,
floats and numeric strings are rejected for `quantity` and `priority`.

## `orders/utils.py`

Small helpers. `normalize_sku` strips whitespace and uppercases a SKU.
`total_units` sums `quantity` over a collection of orders. `orders_from_csv`
parses CSV text with the header `id,sku,quantity,region,priority` into `Order`
objects, treating an empty priority as 0 and raising `ValueError` on a bad
header, wrong field count or non-integer numbers. It does not validate against
the schema, so run `validate_order` on its output.
