# Module notes

## orders/__init__.py

Package entry point for order intake. Re-exports `Order` and
`validate_order` so callers can write `from orders import Order,
validate_order` without knowing the internal layout.

## orders/models.py

Defines `Order`, the domain dataclass with fields `id`, `sku`,
`quantity`, `region`, and `priority` (default 0). Also provides a
human-readable `__str__` and an eval-style `__repr__`.

## orders/utils.py

Small helpers: `orders_from_csv` parses CSV text with header
`id,sku,quantity,region,priority` into `Order` objects, `normalize_sku`
strips and uppercases a SKU, and `total_units` sums quantities across
orders.

## orders/validate.py

App-side validation via `validate_order`, which returns a list of
human-readable error strings (empty when valid). It mirrors the CHECK
constraints in `db/schema.sql` — SKU length 6–16, quantity 1–250
(exposed as `max_quantity()`), region in NA/EU/APAC/LATAM, priority in
{0,1,2} — so the app accepts exactly what the warehouse database
accepts.
