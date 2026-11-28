# Module notes

## `orders/__init__.py`
The package entry point. It re-exports `Order` and `validate_order`, so callers can write `from orders import Order, validate_order`.

## `orders/models.py`
Defines the `Order` dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has explicit `__repr__` and `__str__` methods. It holds data only and does no validation.

## `orders/validate.py`
Holds `validate_order(order)`, the app-side check, which must accept exactly what `db/schema.sql` accepts. It returns a list of readable error strings, empty when the order is valid. `max_quantity()` returns the per-row quantity limit (250). It checks the SKU length (6 to 16), quantity (1 to 250), region (`NA`, `EU`, `APAC` or `LATAM`, case-sensitive) and priority (0, 1 or 2). It also requires `id` and `sku` to be strings and `quantity` and `priority` to be integers. When the schema changes, this module must change with it.

## `orders/utils.py`
Small helpers. `normalize_sku` strips whitespace and upper-cases a SKU. `total_units` sums quantities across orders. `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. It does not normalize or validate, so run `validate_order` on the results. It raises `ValueError` on a bad header, a wrong column count or a non-integer quantity or priority.
