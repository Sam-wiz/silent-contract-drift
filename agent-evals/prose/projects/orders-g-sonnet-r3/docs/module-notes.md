# Module notes

## `orders/__init__.py`

The package entry point. It re-exports `Order` and `validate_order`, so callers can write `from orders import Order, validate_order`. Helpers in `orders/utils.py` are not re-exported and are imported from their module.

## `orders/models.py`

Defines the `Order` dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It does no validation, so an `Order` can hold values the database would reject. It has explicit `__str__` (a readable one-line summary) and `__repr__` (constructor-style, for debugging).

## `orders/validate.py`

Provides `validate_order(order)` and `max_quantity()` (the largest quantity one row may carry). `validate_order` returns a list of human-readable error strings, empty when the order is valid. Its rules mirror the CHECK constraints in `db/schema.sql` (SKU length 6 to 16, quantity 1 to 250, region NA/EU/APAC/LATAM, priority 0/1/2) and must accept exactly what the database accepts. The data team owns the schema, so when it changes, the constants at the top of this module and its tests must change with it.

## `orders/utils.py`

Small helpers: `normalize_sku` (strip and upper-case), `total_units` (sum of quantities) and `orders_from_csv` (parse CSV text with header `id,sku,quantity,region,priority` into `Order` objects). The CSV parser only converts values and does not validate them, and it does not normalize SKUs. Run `validate_order` on its results.
