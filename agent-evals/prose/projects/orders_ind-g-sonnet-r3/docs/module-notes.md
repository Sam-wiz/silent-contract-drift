# Module notes

## `orders/__init__.py`

The package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`. The helpers in `utils` are imported from their own module.

## `orders/models.py`

Defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It carries no validation of its own; it only holds values. It has an explicit `__repr__` (the constructor-style form) and `__str__` (a one-line summary such as `Order o1: 3 x ABC123 -> EU (priority 1)`).

## `orders/validate.py`

Holds `validate_order(order)`, which returns a list of human-readable error strings (empty when the order is valid). It mirrors the constraints in `db/schema.sql` exactly: sku of 6-16 characters, quantity 1-250, region one of NA/EU/APAC/LATAM (case-sensitive), priority 0/1/2, and no nulls in those fields. Values are checked raw, with no trimming or case folding, because the database sees them raw. `max_quantity()` returns the quantity limit (250). When the schema changes, this module must change with it.

## `orders/utils.py`

Small helpers. `normalize_sku` strips whitespace and uppercases a SKU. `total_units` sums `quantity` over a collection of orders. `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects, converting quantity and priority to int (an empty priority becomes 0) and raising `ValueError` with the line number on malformed rows. It parses only; it does not validate, so run `validate_order` on its results.
