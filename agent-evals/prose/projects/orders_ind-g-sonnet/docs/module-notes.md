# Module notes

## `orders/__init__.py`

Package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`. Helpers in `utils` are imported from `orders.utils`.

## `orders/models.py`

Defines the `Order` dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has no validation of its own and defines a readable `__str__` and a dataclass-style `__repr__`.

## `orders/validate.py`

Provides `validate_order(order)`, which returns a list of error strings (empty when valid). It mirrors the CHECK constraints in `db/schema.sql`: sku length 6-16, quantity 1-250, region in NA/EU/APAC/LATAM, priority in 0/1/2. `max_quantity()` returns the quantity limit (250). It also rejects `None`, bools and wrong types. The data team owns the schema, so when it changes, update this module to match.

## `orders/utils.py`

Small typed helpers: `normalize_sku` strips and upper-cases a SKU, `total_units` sums quantities across orders, and `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. Parsing does not validate against the schema, so run `validate_order` on the results.
