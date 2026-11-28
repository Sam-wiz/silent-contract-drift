# Module notes

## `orders/__init__.py`

Package entry point. Re-exports `Order` and `validate_order` so callers can do `from orders import Order, validate_order`.

## `orders/models.py`

Domain model. `Order` is a dataclass with `id`, `sku`, `quantity`, `region`, and `priority` (default 0), plus custom `__repr__` and `__str__` for debugging and display.

## `orders/validate.py`

App-side validation. `validate_order(order)` returns a list of human-readable error strings — empty when valid — mirroring the CHECK constraints in `db/schema.sql` (sku length 6–16, quantity 1–250, region in `REGIONS` = NA/EU/APAC/LATAM, priority in 0/1/2). `max_quantity()` exposes the per-row quantity cap and `split_bulk(order)` chunks oversized orders into DB-acceptable rows with `-1`, `-2`, … id suffixes. It must accept exactly what the database accepts, since anything it rejects that the DB would take (or vice versa) breaks the intake contract.

## `orders/utils.py`

Helpers. `normalize_sku` trims and uppercases SKUs, `total_units` sums order quantities, and `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects (blank/missing priority defaults to 0).
