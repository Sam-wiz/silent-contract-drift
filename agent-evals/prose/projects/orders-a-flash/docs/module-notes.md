# Module notes

## `orders/__init__.py`

Package entry point. Re-exports `Order` from `models` and `validate_order` from `validate` via `__all__`, so callers can do `from orders import Order, validate_order` without reaching into submodules.

## `orders/models.py`

Domain model: `Order` is a dataclass with `id`, `sku`, `quantity`, `region`, and `priority` (default 0). `__str__` gives a one-line human summary (`Order o1: 2x ABC123 (EU, priority 0)`); `__repr__` is the dataclass-generated field-by-field form.

## `orders/validate.py`

App-side validation. `validate_order(order)` mirrors the CHECK constraints in `db/schema.sql` exactly — sku length 6–12, quantity int 1–99, region in NA/EU/APAC, priority in 0/1/2, non-null id — and returns a list of human-readable error strings (empty when valid), so the app never accepts an order the warehouse DB would reject at insert.

## `orders/utils.py`

Helpers. `normalize_sku` strips and uppercases a SKU, `total_units` sums order quantities, and `orders_from_csv` parses CSV text with the `id,sku,quantity,region,priority` header into `Order` objects (blank priority defaults to 0).
