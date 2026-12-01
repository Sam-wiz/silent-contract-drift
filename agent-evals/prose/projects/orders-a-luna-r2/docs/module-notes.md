# Orders module notes

`orders/__init__.py` exposes the `Order` model and `validate_order` function as the package's public interface.

`orders/models.py` defines the `Order` dataclass, including its order fields, default priority, and readable string representations.

`orders/utils.py` contains helpers to normalize SKUs, total order quantities, and parse orders from CSV text.

`orders/validate.py` checks an order against the warehouse SQL schema and returns readable error messages for constraint violations.
