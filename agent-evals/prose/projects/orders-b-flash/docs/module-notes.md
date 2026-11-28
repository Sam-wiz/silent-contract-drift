# Module notes

## orders/models.py

Defines `Order`, a dataclass holding an order's `id`, `sku`, `quantity`, `region`, and `priority` (default 0), plus `__repr__`/`__str__` for debugging and display.

## orders/validate.py

`validate_order(order)` returns a list of human-readable error strings (empty when valid), mirroring the CHECK constraints in `db/schema.sql` so the app accepts exactly what the warehouse database will.

## orders/utils.py

Small helpers: `normalize_sku` (strip + uppercase), `total_units` (sum order quantities), and `orders_from_csv` (parse CSV text with the `id,sku,quantity,region,priority` header into `Order` objects).

## orders/__init__.py

Package entry point; re-exports `Order` and `validate_order` so callers can do `from orders import Order, validate_order`.
