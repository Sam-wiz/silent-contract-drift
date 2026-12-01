# Module notes

**`orders/__init__.py`** is the package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`, and it declares those two names in `__all__`.

**`orders/models.py`** defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). Its `__str__` gives a short readable line, and its `__repr__` gives the full constructor-style form. It contains no validation; that lives in `validate.py`.

**`orders/validate.py`** provides `validate_order`, which returns a list of error strings and an empty list for a valid order. It mirrors the CHECK constraints in `db/schema.sql`: SKU length 6–16, quantity 1–250 (also exposed as `max_quantity()`), region in NA/EU/APAC/LATAM, and priority in 0/1/2. It also rejects values of the wrong Python type, which is stricter than the database. `id` is not checked, because the schema does not constrain it. `split_bulk` splits an order whose quantity exceeds the row limit into pieces with ids `<id>-1`, `<id>-2`, and so on; an order that already fits is returned unchanged.

**`orders/utils.py`** holds small helpers: `normalize_sku` (trim and uppercase), `total_units` (sum of quantities), and `orders_from_csv`, which parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser does not validate the orders it returns; callers should pass them through `validate_order` if they need that.
