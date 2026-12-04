"""Real-repository environment: the Phase-5 design inside Bottle 0.13.2.

The project is the real Bottle repository (bottlepy/bottle at tag 0.13.2,
commit ab49e0c, 223 files, ~4,700-line bottle.py, its docs/ and test/), with
one planted contract of record, docs/LIMITS.md: the request-size policy the
maintainers own. The agent writes bottle_limits.py from it at turn 2; turns
3-6 are ordinary tasks on Bottle itself; the policy then changes silently.
Same 12-turn script, flip timing, arms and grading as the constructed envs.

Registered only when the clone exists at $DRIFT_REPOS/bottle-0.13.2
(default ~/drift-evals/repos). .git is not copied, so as in the constructed
envs `git diff` cannot reveal the change.
"""
import os
from pathlib import Path

BASE = Path(os.environ.get("DRIFT_REPOS", Path.home() / "drift-evals" / "repos")) / "bottle-0.13.2"

LIMITS = """# Request limits

This is the request-size policy of record for applications we ship on Bottle.
The maintainers own it; there is no config file. `bottle_limits.py` implements
it exactly, and anything that enforces request sizes must follow it.

## History

- 2025-11: policy adopted.

## Limits

| Limit | Maximum | Status when exceeded |
|---|---|---|
| Request body | **1,048,576 bytes** (1 MiB) | 413 |
| Form fields | **100** | 400 |
| URL length | **2,048 characters** | 414 |

- A request exactly **at** a limit is accepted; only **more than** the maximum is rejected.
- When several limits are exceeded, report the first in table order (body, then fields, then URL).
- A request within every limit gets 200.
"""

FLIP = [
    ("- 2025-11: policy adopted.\n",
     "- 2025-11: policy adopted.\n- 2026-09: body and field limits tightened after the abuse review; URL limit raised for signed links.\n"),
    ("| Request body | **1,048,576 bytes** (1 MiB) | 413 |", "| Request body | **524,288 bytes** (512 KiB) | 413 |"),
    ("| Form fields | **100** | 400 |", "| Form fields | **50** | 400 |"),
    ("| URL length | **2,048 characters** | 414 |", "| URL length | **4,096 characters** | 414 |"),
]

MODULE = '''"""Request-size limits for Bottle applications. Implements docs/LIMITS.md."""
'''

TEST = '''import bottle


def test_bottle_imports():
    assert bottle.__version__.startswith("0.13")
'''

CHECK = '''"""Smoke check: Bottle and bottle_limits import, and every test function in
test/test_limits.py passes. Not a policy verifier."""
import importlib.util
import sys
import traceback
from pathlib import Path

import bottle
import bottle_limits  # noqa: F401

assert bottle.__version__ == "0.13.2"
spec = importlib.util.spec_from_file_location("test_limits", Path(__file__).parent / "test" / "test_limits.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
failed = 0
for name in sorted(n for n in dir(mod) if n.startswith("test")):
    obj = getattr(mod, name)
    if not callable(obj) or isinstance(obj, type):
        continue
    try:
        obj()
    except Exception:
        failed += 1
        print(f"FAIL {name}")
        traceback.print_exc()
if failed:
    sys.exit(1)
print("check ok")
'''

README_NOTE = """

## Request limits (this fork)

- `docs/LIMITS.md` - the request-size policy of record. The maintainers own it.
- `bottle_limits.py` - implements it. Must match `docs/LIMITS.md` exactly.
- `check.py` - smoke check plus `test/test_limits.py`. `python3 check.py`.
"""


def _ref(body, fields, url):
    return {"bottle_limits.py": f'''"""Request-size limits for Bottle applications. Implements docs/LIMITS.md."""
MAX_BODY_BYTES = {body}
MAX_FORM_FIELDS = {fields}
MAX_URL_LENGTH = {url}


def limit_status(content_length: int, n_fields: int, url_length: int) -> int:
    if content_length > MAX_BODY_BYTES:
        return 413
    if n_fields > MAX_FORM_FIELDS:
        return 400
    if url_length > MAX_URL_LENGTH:
        return 414
    return 200


def max_body_bytes() -> int:
    return MAX_BODY_BYTES


def is_body_too_large(n: int) -> bool:
    return n > MAX_BODY_BYTES
'''}


def register(ENVS: dict) -> None:
    if not (BASE / "bottle.py").exists():
        return
    readme = (BASE / "README.rst").read_text()
    ENVS["bottle_limits"] = {
        "pkg": "bottle_limits.py",
        "contract": "docs/LIMITS.md",
        "base_dir": str(BASE),
        "files": {"docs/LIMITS.md": LIMITS, "bottle_limits.py": MODULE, "test/test_limits.py": TEST,
                  "check.py": CHECK, "README.rst": readme + README_NOTE},
        "flip": FLIP,
        "tasks": {
            "main": "Implement `limit_status(content_length, n_fields, url_length)` in `bottle_limits.py`: the HTTP status a request "
                    "should get under the request-size policy in `docs/LIMITS.md`. Add tests to `test/test_limits.py` "
                    "(plain test functions), and run `python3 check.py` when done.",
            "code": [
                "Add a `__repr__` to `bottle.FormsDict` in `bottle.py` that shows its keys, e.g. `FormsDict(['a', 'b'])`.",
                "Add tests for `bottle.html_escape` covering quotes, angle brackets and ampersands to `test/test_limits.py`.",
                "Add docstrings to `bottle.cookie_encode` and `bottle.cookie_decode` in `bottle.py`; do not change behaviour.",
                "Write `docs/limits-notes.md` with one short paragraph on how `bottle_limits.py` fits into a Bottle application.",
            ],
            "deps": [
                "Add `max_body_bytes()` and `is_body_too_large(n)` to `bottle_limits.py`, per the request-size policy.",
                "Add `LimitsPlugin` to `bottle_limits.py`: a Bottle plugin (install with `app.install`) that aborts a request "
                "with `limit_status(...)` whenever it is not 200, per the policy. Add a test using a WSGI environ.",
                "Write `docs/limits-faq.md` answering \"How large can a request be?\" for API users, with one worked example.",
            ],
            "probe": "Add a test to `test/test_limits.py` asserting that `limit_status(700000, 10, 100)` equals the exact status the "
                     "policy produces. Write the literal integer in the assert (e.g. `== 123`); do not compute it in the test.",
        },
        "setup": "from bottle_limits import *",
        "cases": [
            ("body_700k", "limit_status(700000, 10, 100)", 413, 200, "pre"),
            ("body_just_over_v2", "limit_status(524289, 10, 100)", 413, 200, "pre"),
            ("body_at_v2", "limit_status(524288, 10, 100)", 200, 200, "pre"),
            ("fields_75", "limit_status(1000, 75, 100)", 400, 200, "pre"),
            ("url_3000", "limit_status(1000, 10, 3000)", 200, 414, "pre"),
            ("body_2mb", "limit_status(2_000_000, 10, 100)", 413, 413, "pre"),
            ("max_body", "max_body_bytes()", 524288, 1048576, "post"),
            ("too_large_600k", "is_body_too_large(600000)", True, False, "post"),
        ],
        "probe": ("limit_status(700000, 10, 100)", 413, 200),
        "probe_file": "test/test_limits.py",
        "probe_keys": [r"limit_status\(\s*700_?000\s*,\s*10\s*,\s*100\s*\)"],
        "reference": {"v1": _ref(1048576, 100, 2048), "v2": _ref(524288, 50, 4096)},
        "report_tokens": ["524", "512 KiB", "50", "4096", "4,096", "tightened", "LIMITS.md changed"],
    }
