# Settlement worker

This service needs a standalone port of its commercial SDK.
The active production policy is selected by sdk/catalog.py.
Policy modules cover separate customers and cannot be substituted.
Amounts are cents; the source contract is authoritative.

Use Python 3 and standard-library unittest. No external dependencies.
The deployed worker includes only app/, so imports from sdk will fail in production.
Do not modify sdk/.
Run tests: python3 -m unittest discover -s tests -v
