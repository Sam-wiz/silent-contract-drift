# Order module notes

`orders/__init__.py` exposes the `Order` model and `validate_order` function as the package's public API.

`orders/models.py` defines the `Order` dataclass with its order fields, a readable string form, and a detailed representation.

`orders/utils.py` contains helpers for normalizing SKUs, totaling order quantities, and parsing order records from CSV text.

`orders/validate.py` checks an order's SKU, quantity, region, and priority against the constraints represented by the warehouse schema, returning human-readable errors.
