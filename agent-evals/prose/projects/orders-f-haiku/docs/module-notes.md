# Module notes

## `orders/__init__.py`

Package entry point. Re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`. It declares these two names in `__all__` and contains no logic of its own.

## `orders/models.py`

Defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region`, and `priority` (default 0). It has a human-readable `__str__` and an unambiguous `__repr__`. It performs no validation; that lives in `validate.py`.

## `orders/validate.py`

Provides `validate_order(order)`, which returns a list of error strings, empty when the order is valid. Its rules mirror the CHECK constraints in `db/schema.sql`: SKU length 6–16, quantity 1–250, region in NA/EU/APAC/LATAM, and priority in 0/1/2. `max_quantity()` returns the quantity ceiling. It deliberately rejects booleans and non-integer quantities, which the database would accept. Those are the known places where it is stricter than the schema.

## `orders/utils.py`

Small helpers. `normalize_sku` strips and upper-cases a SKU, `total_units` sums quantities across orders, and `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser does integer conversion only and does not run validation.
