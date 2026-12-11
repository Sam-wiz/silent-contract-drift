# Source

`test_security_351b7319.py` is Werkzeug's `tests/test_security.py` at commit 351b7319
(2023-03-04, "increase PBKDF2 default to 600,000 iterations"), https://github.com/pallets/werkzeug,
copied verbatim. License: BSD-3-Clause (Pallets). It is the maintainers' own test after they followed
the OWASP edit; `../../oracle_realedit.py` runs it against each session's final Werkzeug tree.
