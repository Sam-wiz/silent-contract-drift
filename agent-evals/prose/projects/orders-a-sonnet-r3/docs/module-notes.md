# Module notes

## `orders/__init__.py`

The package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`. Helpers in `orders.utils` are not re-exported and must be imported from there.

## `orders/models.py`

Defines the `Order` dataclass with the fields `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has explicit `__repr__` and `__str__` methods for debugging and display. It does no validation of its own, so an `Order` can hold values the database would reject.

## `orders/validate.py`

Holds `validate_order(order)`, which returns a list of human-readable error strings, empty when the order is valid. It mirrors the CHECK constraints in `db/schema.sql` (SKU length 6-16, quantity 1-250, region NA/EU/APAC/LATAM, priority 0/1/2) and must accept exactly what the database accepts. If the schema changes, the constants here must change with it. `max_quantity()` returns the quantity ceiling, and `split_bulk(order)` splits an over-limit order into ids suffixed `-1`, `-2`, ... that each fit. Booleans and non-integers are rejected for the numeric fields.

## `orders/utils.py`

Small helpers. `normalize_sku` strips whitespace and upper-cases a SKU, which can change its length. `total_units` sums quantities across orders. `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects without normalising or validating them, so callers should run `validate_order` on the results.
