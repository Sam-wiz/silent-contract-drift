# Module notes

`orders/__init__.py` is the package entry point: it re-exports `Order` and
`validate_order` so callers can do `from orders import Order`.

`orders/models.py` defines the domain model, `Order`, a dataclass holding
`id`, `sku`, `quantity`, `region`, and `priority` (default 0), with `__str__`
for a compact one-line summary and `__repr__` in constructor form.

`orders/utils.py` holds helpers: `normalize_sku` (trim + uppercase),
`total_units` (sum order quantities), and `orders_from_csv` (parse CSV text
with the `id,sku,quantity,region,priority` header into `Order` objects).

`orders/validate.py` implements `validate_order`, which returns a list of
human-readable error strings — empty when the order is valid — mirroring the
CHECK constraints in `db/schema.sql`: sku length 6–12, quantity integer
1–99, region in NA/EU/APAC, priority in 0–2.
