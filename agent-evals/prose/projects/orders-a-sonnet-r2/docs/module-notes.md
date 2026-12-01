# Module notes

## `orders/__init__.py`

Package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`; everything else is imported from its own module.

## `orders/models.py`

Defines the `Order` dataclass with fields `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has explicit `__repr__` (constructor-style) and `__str__` (a readable one-line summary). It holds data only and does no validation, so an `Order` can be built with values the database would reject.

## `orders/validate.py`

Provides `validate_order(order)`, which returns a list of human-readable error strings (empty when the order is valid). It mirrors the CHECK constraints in `db/schema.sql`, which is the source of truth and is owned by the data team: SKU length 6-16, quantity 1-250, region one of NA/EU/APAC/LATAM, priority 0/1/2, and no missing values. Values are checked as given, with no stripping or case folding, and types are checked strictly (for example, booleans and numeric strings are rejected for integer fields). If the schema changes, this module must change with it.

## `orders/utils.py`

Small helpers. `orders_from_csv(text)` parses CSV with the header `id,sku,quantity,region,priority` into `Order` objects, converting quantity and priority to integers (a blank priority becomes 0) and raising `ValueError` on a bad header, wrong column count or non-integer number. It deliberately leaves value constraints to `validate_order`. `normalize_sku(sku)` strips whitespace and uppercases a SKU, and `total_units(orders)` sums quantities; neither is applied automatically by the parser or validator.
