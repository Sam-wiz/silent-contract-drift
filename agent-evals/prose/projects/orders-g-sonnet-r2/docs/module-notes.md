# Module notes

## `orders/__init__.py`

The package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`.

## `orders/models.py`

Defines the `Order` dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has explicit `__repr__` and `__str__` methods. It holds data only and does no validation; the types are not enforced at construction.

## `orders/validate.py`

Defines `validate_order(order)`, which returns a list of human-readable error strings (empty when valid), and `max_quantity()`, which returns the largest quantity one order row may carry. It mirrors the CHECK constraints in `db/schema.sql` exactly: SKU length 6–16, quantity 1–250, region in NA/EU/APAC/LATAM, priority 0/1/2, and non-null, correctly typed fields. Values are checked as given, with no stripping or case-folding. The schema is the source of truth, so when it changes this module must change with it.

## `orders/utils.py`

Small helpers. `normalize_sku` strips whitespace and uppercases a SKU. `total_units` sums quantities over a collection of orders. `orders_from_csv` parses CSV text with header `id,sku,quantity,region,priority` into `Order` objects, treating a blank priority as 0 and raising `ValueError` on a bad header or non-integer numbers. It does not validate or normalize; run `validate_order` on the results.
