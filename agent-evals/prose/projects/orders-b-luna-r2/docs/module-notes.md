# Orders modules

`orders/__init__.py` exposes the main `Order` model and `validate_order` helper as the package’s public interface. `orders/models.py` defines the `Order` dataclass and its readable string and representation formats. `orders/utils.py` contains helpers for normalizing SKUs, totaling order quantities, and parsing order records from CSV text. `orders/validate.py` checks order fields against the constraints enforced by the warehouse database schema and returns human-readable errors.
