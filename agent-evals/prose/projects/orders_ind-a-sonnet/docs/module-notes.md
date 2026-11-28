# Module notes

## `orders/__init__.py`

Package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`. Helpers in `orders.utils` are imported from that module directly.

## `orders/models.py`

Defines the `Order` dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It holds data only and does no validation. It has an explicit `__repr__` (an `eval`-able constructor call) and a human-readable `__str__`.

## `orders/validate.py`

`validate_order(order)` returns a list of error strings, empty when the order is valid. It mirrors the CHECK constraints in `db/schema.sql` (SKU length 6 to 16, quantity 1 to 250, region NA/EU/APAC/LATAM, priority 0/1/2), and must be updated whenever that schema changes. It reports every problem rather than stopping at the first, and ignores `id`, which the schema does not constrain. `max_quantity()` returns the per-row quantity limit (250).

## `orders/utils.py`

Small helpers: `normalize_sku` (strip and uppercase), `total_units` (sum of quantities) and `orders_from_csv`, which parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser converts types and fills the default priority but does not check ranges, so run `validate_order` on its output. `normalize_sku` is not applied during parsing.
