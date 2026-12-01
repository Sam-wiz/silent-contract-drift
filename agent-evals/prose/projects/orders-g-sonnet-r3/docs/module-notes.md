# Module notes

## `orders/__init__.py`

Package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`.

## `orders/models.py`

Defines the `Order` dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has explicit `__repr__` and `__str__` methods; the `repr` is the full constructor form and the `str` is a short human-readable line. It holds no validation logic.

## `orders/validate.py`

App-side validation. `validate_order(order)` returns a list of human-readable error strings, empty when the order is valid, and reports every failing field. It must accept exactly what `db/schema.sql` accepts: SKU length 6-16, quantity 1-250, region `NA`/`EU`/`APAC`/`LATAM`, priority 0/1/2. Types are checked strictly (no bools, floats or numeric strings), and `id` must be a string. `max_quantity()` returns the quantity ceiling (250). If the schema changes, this module must change with it.

## `orders/utils.py`

Small helpers. `normalize_sku` strips whitespace and uppercases a SKU, `total_units` sums quantities over orders, and `orders_from_csv` parses CSV text with header `id,sku,quantity,region,priority` into `Order` objects (blank priority means 0; malformed rows raise `ValueError`). None of them validate against the schema; use `validate_order` for that.
