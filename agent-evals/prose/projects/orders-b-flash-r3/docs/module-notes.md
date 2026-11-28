# Module notes

## `orders/__init__.py`

Package entry point for order intake. It re-exports `Order` and `validate_order` and declares them in `__all__`, so callers can do `from orders import Order, validate_order` without reaching into submodules.

## `orders/models.py`

Defines the `Order` dataclass — the domain object for a warehouse order with `id`, `sku`, `quantity`, `region`, and `priority` (defaulting to 0). It also provides a field-by-field `__repr__` for debugging and a one-line `__str__` summary for logs and messages.

## `orders/utils.py`

Small stateless helpers: `normalize_sku` trims and uppercases an SKU, `total_units` sums quantities across orders, and `orders_from_csv` parses CSV text with the `id,sku,quantity,region,priority` header into `Order` objects (blank priority becomes the default 0). It does no validation — that's `validate_order`'s job.

## `orders/validate.py`

App-side validation that mirrors the CHECK constraints in `db/schema.sql`: SKU length 6–12, quantity 1–99, region in {NA, EU, APAC}, priority in {0, 1, 2}. `validate_order` returns a list of human-readable error strings — empty means the order will be accepted by the warehouse database.
