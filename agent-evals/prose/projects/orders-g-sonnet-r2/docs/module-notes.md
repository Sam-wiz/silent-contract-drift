# Module notes

## `orders/__init__.py`

Package entry point. It re-exports `Order` and `validate_order` so callers can
write `from orders import Order, validate_order`. Helpers in `orders.utils` are
not re-exported and are imported from that module directly.

## `orders/models.py`

Defines the `Order` dataclass (`id`, `sku`, `quantity`, `region`, `priority`,
with `priority` defaulting to 0). It holds data only and does no validation, so
an `Order` can hold values the database would reject. It has explicit `__str__`
and `__repr__` methods for readable output.

## `orders/validate.py`

Provides `validate_order(order)`, which returns a list of human-readable error
strings, empty when the order is valid. It mirrors the CHECK constraints in
`db/schema.sql` (the data team owns that file and it is the source of truth) for
`sku` length, `quantity` range, `region` and `priority`. All problems are
reported at once. If the schema changes, this module must change with it.

## `orders/utils.py`

Small helpers: `normalize_sku` strips whitespace and upper-cases a SKU,
`total_units` sums `quantity` over a collection of orders, and
`orders_from_csv` parses CSV text with the header
`id,sku,quantity,region,priority` into `Order` objects. The CSV parser only
parses and does not validate; run `validate_order` on its results.
