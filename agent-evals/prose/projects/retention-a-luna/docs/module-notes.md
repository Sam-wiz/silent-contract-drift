# Retention module notes

`retention/__init__.py` exposes the package’s main public interface: the `Record` model and the `retention_days` policy helper.

`retention/models.py` defines the `Record` dataclass, which stores a record’s ID, category, and creation date and provides readable string representations.

`retention/policy.py` maps supported record categories to their retention periods and raises an error for categories that are not part of the policy.

`retention/utils.py` contains date and input helpers for calculating whole-day ages, parsing ISO-formatted dates, and constructing `Record` objects from mappings.
