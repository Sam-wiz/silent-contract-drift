# Module notes

**`orders/__init__.py`** is the package entry point. It re-exports `Order` and `validate_order` and lists them in `__all__`, so callers can write `from orders import Order, validate_order`.

**`orders/models.py`** defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has a readable `__str__` and a constructor-style `__repr__`, and it does no validation itself; that is left to `validate_order`.

**`orders/validate.py`** implements `validate_order(order)`, which returns a list of human-readable error strings (empty when valid). It mirrors the CHECK constraints in `db/schema.sql`: sku length 6–16, quantity 1–250, region one of NA/EU/APAC/LATAM (case-sensitive), and priority one of 0/1/2. `max_quantity()` returns the quantity upper bound (250). It also rejects values of the wrong Python type, including `bool` and `float`, which SQLite would otherwise coerce; the tests compare its verdicts against a real SQLite database built from the schema.

**`orders/utils.py`** holds helpers: `normalize_sku` (strip and upper-case), `total_units` (sum of quantities), and `orders_from_csv`, which parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. It raises `ValueError` on a bad header, a malformed row, or a non-integer quantity or priority, and treats a blank priority as 0. Parsing does not apply the business rules in `validate_order`.
