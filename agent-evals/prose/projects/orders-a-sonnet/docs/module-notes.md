# Module notes

## `orders/__init__.py`

Package entry point. It re-exports `Order` and `validate_order`, so callers can write `from orders import Order, validate_order`. Helpers in `orders.utils` are not re-exported and are imported from their own module.

## `orders/models.py`

Defines the `Order` dataclass with fields `id`, `sku`, `quantity`, `region` and `priority` (default 0). It holds values as given and does no checking of its own. `__repr__` gives an `Order(id=..., ...)` form that round-trips through `eval`, and `__str__` gives a one-line summary such as `Order o1: 4 x ABC123 to EU (priority 2)`.

## `orders/validate.py`

Holds `validate_order(order)` and `max_quantity()` (the quantity CHECK's upper bound). `validate_order` returns a list of human-readable error strings, empty when the order is valid. It mirrors the CHECK constraints in `db/schema.sql` (sku length 6-16, quantity 1-250, region in NA/EU/APAC/LATAM, priority in 0/1/2) and also requires a non-empty string `id`. The schema is the source of truth and is owned by the data team. The limits are duplicated here as constants at the top of the file, so a schema change must be copied across by hand. The sku is checked unnormalized, because that is what the database sees.

## `orders/utils.py`

Small helpers. `orders_from_csv(text)` parses CSV with header `id,sku,quantity,region,priority` into `Order` objects. It converts quantity and priority to integers (a blank priority becomes 0) and raises `ValueError` with the line number on malformed rows, but leaves range and region checks to `validate_order`. `normalize_sku` strips and uppercases a sku, and `total_units` sums quantities across orders. Neither the parser nor the validator calls `normalize_sku`.
