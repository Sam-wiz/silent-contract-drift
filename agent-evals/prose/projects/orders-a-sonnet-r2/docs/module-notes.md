# Module notes

## `orders/__init__.py`

Package entry point. It re-exports `Order` and `validate_order`, so callers can write `from orders import Order, validate_order`. Nothing else is exported from here; helpers live in `orders.utils`.

## `orders/models.py`

Defines the `Order` dataclass (`id`, `sku`, `quantity`, `region`, `priority`, with `priority` defaulting to 0). It holds data only and performs no validation, so an `Order` can carry values the database would reject. It has an explicit `__repr__` and a readable `__str__`.

## `orders/validate.py`

Provides `max_quantity()` (the largest quantity one row may carry) and `validate_order(order)`, which returns a list of human-readable error strings, empty when the order is valid. It mirrors the CHECK and NOT NULL constraints in `db/schema.sql` exactly: SKU length 6 to 16, quantity 1 to 250, region one of `NA`, `EU`, `APAC`, `LATAM`, and priority 0, 1 or 2. Values are not stripped or case-folded, because the database compares them as given. `id` is not checked, since the schema puts no constraint on it. If the schema changes, this module must change with it.

## `orders/utils.py`

Small helpers. `normalize_sku` strips whitespace and upper-cases a SKU, but it is not applied automatically and is not part of validation. `total_units` sums the quantities of a collection of orders. `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects, keeping values as given and treating an empty priority as 0. It raises `ValueError` on malformed input but does not check ranges; run `validate_order` on the results.
