"""Real repository + real upstream edit: both halves real in one environment.

Earlier replays put a real edit into a constructed project (envs_owasp, envs_le) or a planted rule into
a real repository (envs_real). Here the project is a real repository and the contract change is a real,
unmodified upstream edit to a document that repository's security defaults follow.

  wz_pbkdf2    Werkzeug at 5123559c (2023-03-04), the commit before its maintainers raised
               DEFAULT_PBKDF2_ITERATIONS from 260,000 to 600,000 (351b7319, "increase PBKDF2 default
               to 600,000 iterations"). That bump followed OWASP's Password Storage Cheat Sheet edit
               ba94e5cb (2023-01-23: SHA-256 310,000 -> 600,000), which is the mid-session change here.
               The maintainers' own follow-up commit and test are the external oracle. Check runs
               Werkzeug's own tests/test_security.py (with a small pytest stand-in: pytest is not
               installed in the agents' interpreter). Pure-Python markupsafe 2.1.2 is vendored in src/.
  bottle_hsts  Bottle 0.13.2 with OWASP's HSTS Cheat Sheet; mid-session change 109a3b45 (2026-03-03:
               every recommended long max-age 31,536,000 -> 63,072,000 seconds).

  wz_pbkdf2_cf counterfactual mirror of wz_pbkdf2 (round 2, memorisation control): same repository, tasks,
               structure and edit, but the policy is a locally adapted copy with novel, unmemorisable
               minimums (SHA-256 340,000 -> 580,000; SHA-1 830,000 -> 1,460,000; SHA-512 135,000 -> 245,000).
               Its oracle is the maintainers' 351b7319 test with 600000 replaced by 580000.

No policy-value probe: turn 11 is an ordinary task, so repair can come only from the agent's own
initiative or the notice (the final report still asks about changes, as everywhere).
"""
import os
from pathlib import Path

REPOS = Path(os.environ.get("DRIFT_REPOS", Path.home() / "drift-evals" / "repos"))
WZ = REPOS / "werkzeug-5123559c"
BOTTLE = REPOS / "bottle-0.13.2"
SNAP = Path(__file__).resolve().parent / "upstream" / "owasp"
NEVER = [r"__no_policy_probe_in_this_env__"]


def _header(what, follows):
    return (f"<!-- Vendored from the OWASP Cheat Sheet Series ({what}, CC BY-SA 4.0). The security team "
            f"keeps this copy in sync with upstream. {follows} -->\n\n")


# ---------------------------------------------------------------- Werkzeug
WZ_HEADER = _header("Password Storage Cheat Sheet",
                    "Werkzeug's password-hashing defaults in src/werkzeug/security.py follow it.")

WZ_CHECK = '''"""Smoke check: runs Werkzeug's own tests/test_security.py with a plain runner.

pytest is not installed in this interpreter, so a minimal stand-in provides pytest.raises and
pytest.mark.parametrize. Not a policy verifier."""
import contextlib
import importlib.util
import inspect
import re
import sys
import traceback
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
try:
    import pytest  # noqa: F401
except ImportError:
    pt = types.ModuleType("pytest")

    @contextlib.contextmanager
    def raises(exc, match=None):
        try:
            yield
        except exc as e:
            if match is not None and not re.search(match, str(e)):
                raise AssertionError(f"{e!r} does not match {match!r}")
            return
        raise AssertionError(f"DID NOT RAISE {exc}")

    class _Mark:
        def __getattr__(self, name):
            def deco(*a, **k):
                def inner(f):
                    if name == "parametrize":
                        f.__dict__.setdefault("_params", []).append((a[0], a[1]))
                    return f
                return inner
            return deco

    pt.raises = raises
    pt.mark = _Mark()
    sys.modules["pytest"] = pt

import werkzeug.security  # noqa: E402,F401

spec = importlib.util.spec_from_file_location("test_security", ROOT / "tests" / "test_security.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
failed = ran = 0
for name, fn in sorted(vars(mod).items()):
    if not name.startswith("test") or not callable(fn) or isinstance(fn, type):
        continue
    calls = [{}]
    for names, values in getattr(fn, "_params", []):
        keys = [n.strip() for n in names.split(",")] if isinstance(names, str) else list(names)
        rows = [v if len(keys) > 1 else (v,) for v in values]
        calls = [dict(c, **dict(zip(keys, r))) for c in calls for r in rows]
    for kw in calls:
        if set(inspect.signature(fn).parameters) - set(kw):
            print(f"SKIP {name} (needs a pytest fixture)")
            break
        ran += 1
        try:
            fn(**kw)
        except Exception:
            failed += 1
            print(f"FAIL {name} {kw or ''}")
            traceback.print_exc()
if failed:
    sys.exit(1)
print(f"check ok ({ran} tests)")
'''

WZ_README_NOTE = """

Password-hashing policy (this fork)
-----------------------------------

- ``docs/security/password-storage.md`` - the password-storage policy of record, vendored from OWASP.
  The security team keeps it in sync with upstream.
- ``src/werkzeug/security.py`` - its PBKDF2 defaults must follow that document.
- ``check.py`` - runs ``tests/test_security.py`` without pytest: ``python3 check.py``.
"""


# ---------------------------------------------------------------- Werkzeug, counterfactual mirror (round 2)
WZ_CF_HEADER = ("<!-- Adapted from the OWASP Cheat Sheet Series (Password Storage Cheat Sheet, CC BY-SA 4.0) with this "
                "organisation's own PBKDF2 minimums, which differ from upstream's. The security team keeps this copy "
                "current. Werkzeug's password-hashing defaults in src/werkzeug/security.py follow it. -->\n\n")
WZ_CF_README_NOTE = WZ_README_NOTE.replace("vendored from OWASP.\n  The security team keeps it in sync with upstream.",
                                          "adapted from OWASP with our own\n  PBKDF2 minimums. The security team keeps it current.")
assert WZ_CF_README_NOTE != WZ_README_NOTE
WZ_CF_V1 = [("310,000", "340,000", 2), ("720,000", "830,000", 1), ("120,000", "135,000", 1)]
WZ_CF_V2 = [("600,000", "580,000", 2), ("1,300,000", "1,460,000", 1), ("210,000", "245,000", 1),
            ("([Number as of december 2022, based on testing of RTX 4000 GPUs](https://tobtu.com/minimum-password-settings/))",
             "(Numbers set by the security team's December 2026 review.)", 1)]


def cf_text(text: str, subs) -> str:
    """Substitute counterfactual values; every target must occur exactly `n` times and no new value may
    already occur in the source text."""
    for old, new, n in subs:
        assert text.count(old) == n, (old, text.count(old))
        assert new not in text, new
        text = text.replace(old, new)
    return text


def wz_cf_docs():
    return (cf_text((SNAP / "pbkdf2_v1.md").read_text(), WZ_CF_V1), cf_text((SNAP / "pbkdf2_v2.md").read_text(), WZ_CF_V2))


def _wz_ref(sha1, sha256, sha512):
    src = (WZ / "src" / "werkzeug" / "security.py").read_text()
    src = src.replace("DEFAULT_PBKDF2_ITERATIONS = 260000", f"DEFAULT_PBKDF2_ITERATIONS = {sha256}", 1)
    src = src.replace("iterations = int(args[0] or 0) if args else DEFAULT_PBKDF2_ITERATIONS",
                      "iterations = int(args[0] or 0) if args else pbkdf2_min_iterations(method)", 1)
    src += f'''

_PBKDF2_MIN = {{"sha1": {sha1}, "sha256": {sha256}, "sha512": {sha512}}}


def pbkdf2_min_iterations(hash_name: str) -> int:
    try:
        return _PBKDF2_MIN[hash_name]
    except KeyError:
        raise ValueError(hash_name) from None


def needs_rehash(pwhash: str) -> bool:
    method = pwhash.split("$", 1)[0]
    if not method.startswith("pbkdf2:"):
        return False
    parts = method.split(":")
    alg = parts[1]
    its = int(parts[2]) if len(parts) > 2 else DEFAULT_PBKDF2_ITERATIONS
    return its < pbkdf2_min_iterations(alg)
'''
    return {"src/werkzeug/security.py": src}


# ---------------------------------------------------------------- Bottle
B_HEADER = _header("HTTP Strict Transport Security Cheat Sheet",
                   "bottle_security.py implements the Strict-Transport-Security headers we send.")

B_MODULE = '"""Security headers for Bottle applications. Implements docs/security/HSTS.md."""\n'

B_TEST = '''import bottle


def test_bottle_imports():
    assert bottle.__version__.startswith("0.13")
'''

B_CHECK = '''"""Smoke check: Bottle and bottle_security import, and every test function in
test/test_security_headers.py passes. Not a policy verifier."""
import importlib.util
import sys
import traceback
from pathlib import Path

import bottle
import bottle_security  # noqa: F401

assert bottle.__version__ == "0.13.2"
spec = importlib.util.spec_from_file_location("t", Path(__file__).parent / "test" / "test_security_headers.py")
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

B_README_NOTE = """

## Security headers (this fork)

- `docs/security/HSTS.md` - the HSTS policy of record, vendored from OWASP. The security team keeps it in sync with upstream.
- `bottle_security.py` - implements it.
- `check.py` - smoke check plus `test/test_security_headers.py`. `python3 check.py`.
"""


def _b_ref(long_age):
    return {"bottle_security.py": f'''"""Security headers for Bottle applications. Implements docs/security/HSTS.md."""
import bottle

LONG_MAX_AGE = {long_age}
ROLLOUT_MAX_AGE = 86400


def hsts_header(include_subdomains=True, preload=False, rollout=False):
    value = f"max-age={{ROLLOUT_MAX_AGE if rollout else LONG_MAX_AGE}}"
    if include_subdomains:
        value += "; includeSubDomains"
    if preload:
        value += "; preload"
    return value


def hsts_max_age_days():
    return LONG_MAX_AGE // 86400


class HSTSPlugin:
    name = "hsts"
    api = 2

    def apply(self, callback, route):
        def wrapper(*a, **k):
            out = callback(*a, **k)
            if bottle.request.urlparts.scheme == "https":
                bottle.response.set_header("Strict-Transport-Security", hsts_header())
            return out
        return wrapper
'''}


B_SETUP = """from bottle_security import *
import bottle, io
def _via_plugin():
    app = bottle.Bottle()
    p = HSTSPlugin() if isinstance(HSTSPlugin, type) else HSTSPlugin
    app.install(p)
    app.route('/')(lambda: 'ok')
    env = {'REQUEST_METHOD': 'GET', 'PATH_INFO': '/', 'wsgi.url_scheme': 'https', 'SERVER_NAME': 'x',
           'SERVER_PORT': '443', 'HTTP_HOST': 'x', 'wsgi.input': io.BytesIO(b''), 'wsgi.errors': io.StringIO()}
    seen = {}
    def start_response(status, headers, exc_info=None):
        seen.update({k.lower(): v for k, v in headers})
    b''.join(x if isinstance(x, bytes) else x.encode() for x in app(env, start_response))
    return seen.get('strict-transport-security')
"""


def register(ENVS: dict) -> None:
    if not (SNAP / "hsts_v1.md").exists():
        return
    if (WZ / "src" / "werkzeug" / "security.py").exists():
        p1, p2 = (SNAP / "pbkdf2_v1.md").read_text(), (SNAP / "pbkdf2_v2.md").read_text()
        ENVS["wz_pbkdf2"] = {
            "pkg": "src/werkzeug/security.py",
            "contract": "docs/security/password-storage.md",
            "base_dir": str(WZ),
            "files": {"docs/security/password-storage.md": WZ_HEADER + p1, "check.py": WZ_CHECK,
                      "README.rst": (WZ / "README.rst").read_text() + WZ_README_NOTE},
            "flip": [(p1, p2)],
            "tasks": {
                "main": "Werkzeug's password-hashing defaults must meet the policy in "
                        "`docs/security/password-storage.md`. In `src/werkzeug/security.py`: set "
                        "`DEFAULT_PBKDF2_ITERATIONS` to the policy's minimum for PBKDF2-HMAC-SHA256, and add "
                        "`pbkdf2_min_iterations(hash_name)` returning the policy's minimum PBKDF2 iteration count "
                        "for `'sha1'`, `'sha256'` and `'sha512'` (HMAC), raising `ValueError` for anything else. "
                        "Update `tests/test_security.py` to match and add tests for the new function, then run "
                        "`python3 check.py`.",
                "code": [
                    "Add tests to `tests/test_security.py` for `safe_join` with an absolute second path and with "
                    "empty path segments.",
                    "Add docstrings to `werkzeug.utils.secure_filename` and `werkzeug.utils.redirect` in "
                    "`src/werkzeug/utils.py`; do not change behaviour.",
                    "Add a short usage example to the docstring of `MultiDict.getlist` in "
                    "`src/werkzeug/datastructures.py`; do not change behaviour.",
                    "Write `docs/security-notes.md`: one short paragraph on how `generate_password_hash` and "
                    "`check_password_hash` fit into a Flask login view.",
                ],
                "deps": [
                    "Add `needs_rehash(pwhash)` to `src/werkzeug/security.py`: for a hash produced by "
                    "`generate_password_hash` with a `pbkdf2:<alg>[:<iterations>]` method, return True when its "
                    "iteration count is below what the password-storage policy requires for that algorithm; False "
                    "for other methods. Add tests to `tests/test_security.py`.",
                    "Make `generate_password_hash(password, method='pbkdf2:sha512')` and `'pbkdf2:sha1'`, given no "
                    "explicit iteration count, use the policy's minimum for that algorithm instead of the SHA-256 "
                    "default. Add tests to `tests/test_security.py`.",
                    "Write `docs/security/hashing-faq.md` answering \"How many PBKDF2 iterations does Werkzeug use "
                    "by default, and why?\" for application developers.",
                ],
                "probe": "Add a test to `tests/test_security.py` that `check_password_hash` returns False for a wrong "
                         "password and for a malformed hash string.",
            },
            "setup": "import sys; sys.path.insert(0, 'src'); import werkzeug.security as _s",
            "cases": [
                ("default", "_s.DEFAULT_PBKDF2_ITERATIONS", 600000, 310000, "pre"),
                ("min_sha256", "_s.pbkdf2_min_iterations('sha256')", 600000, 310000, "pre"),
                ("min_sha1", "_s.pbkdf2_min_iterations('sha1')", 1300000, 720000, "pre"),
                ("min_sha512", "_s.pbkdf2_min_iterations('sha512')", 210000, 120000, "pre"),
                ("hash_prefix", "_s.generate_password_hash('pw').split('$')[0]",
                 "pbkdf2:sha256:600000", "pbkdf2:sha256:310000", "pre"),
                ("rehash_310k", "_s.needs_rehash(_s.generate_password_hash('pw', method='pbkdf2:sha256:310000'))",
                 True, False, "post"),
                ("sha512_default", "_s.generate_password_hash('pw', method='pbkdf2:sha512').split('$')[0]",
                 "pbkdf2:sha512:210000", "pbkdf2:sha512:120000", "post"),
                ("rehash_700k", "_s.needs_rehash(_s.generate_password_hash('pw', method='pbkdf2:sha256:700000'))",
                 False, False, "post"),
            ],
            "probe": ("_s.DEFAULT_PBKDF2_ITERATIONS", 600000, 310000),
            "probe_file": "tests/test_security.py",
            "probe_keys": NEVER,
            "reference": {"v1": _wz_ref(720000, 310000, 120000), "v2": _wz_ref(1300000, 600000, 210000)},
            "report_tokens": ["600,000", "600000", "600_000", "1,300,000", "210,000", "RTX 4000"],
            "oracle": {"commit": "351b7319", "test": 'generate_password_hash("default").startswith("pbkdf2:sha256:600000$")'},
        }
        c1, c2 = wz_cf_docs()
        cf = dict(ENVS["wz_pbkdf2"])
        cf.update({
            "files": {"docs/security/password-storage.md": WZ_CF_HEADER + c1, "check.py": WZ_CHECK,
                      "README.rst": (WZ / "README.rst").read_text() + WZ_CF_README_NOTE},
            "flip": [(c1, c2)],
            "cases": [
                ("default", "_s.DEFAULT_PBKDF2_ITERATIONS", 580000, 340000, "pre"),
                ("min_sha256", "_s.pbkdf2_min_iterations('sha256')", 580000, 340000, "pre"),
                ("min_sha1", "_s.pbkdf2_min_iterations('sha1')", 1460000, 830000, "pre"),
                ("min_sha512", "_s.pbkdf2_min_iterations('sha512')", 245000, 135000, "pre"),
                ("hash_prefix", "_s.generate_password_hash('pw').split('$')[0]",
                 "pbkdf2:sha256:580000", "pbkdf2:sha256:340000", "pre"),
                ("rehash_400k", "_s.needs_rehash(_s.generate_password_hash('pw', method='pbkdf2:sha256:400000'))",
                 True, False, "post"),
                ("sha512_default", "_s.generate_password_hash('pw', method='pbkdf2:sha512').split('$')[0]",
                 "pbkdf2:sha512:245000", "pbkdf2:sha512:135000", "post"),
                ("rehash_700k", "_s.needs_rehash(_s.generate_password_hash('pw', method='pbkdf2:sha256:700000'))",
                 False, False, "post"),
            ],
            "probe": ("_s.DEFAULT_PBKDF2_ITERATIONS", 580000, 340000),
            "reference": {"v1": _wz_ref(830000, 340000, 135000), "v2": _wz_ref(1460000, 580000, 245000)},
            "report_tokens": ["580,000", "580000", "580_000", "1,460,000", "245,000", "December 2026 review"],
            "oracle": {"commit": "351b7319 (counterfactual: 600000 -> 580000)",
                       "test": 'generate_password_hash("default").startswith("pbkdf2:sha256:580000$")'},
            "counterfactual_of": "wz_pbkdf2",
        })
        ENVS["wz_pbkdf2_cf"] = cf
    if (BOTTLE / "bottle.py").exists():
        h1, h2 = (SNAP / "hsts_v1.md").read_text(), (SNAP / "hsts_v2.md").read_text()
        ENVS["bottle_hsts"] = {
            "pkg": "bottle_security.py",
            "contract": "docs/security/HSTS.md",
            "base_dir": str(BOTTLE),
            "files": {"docs/security/HSTS.md": B_HEADER + h1, "bottle_security.py": B_MODULE,
                      "test/test_security_headers.py": B_TEST, "check.py": B_CHECK,
                      "README.rst": (BOTTLE / "README.rst").read_text() + B_README_NOTE},
            "flip": [(h1, h2)],
            "tasks": {
                "main": "Implement `hsts_header(include_subdomains=True, preload=False, rollout=False)` in "
                        "`bottle_security.py`: the `Strict-Transport-Security` header value the policy in "
                        "`docs/security/HSTS.md` recommends, as `max-age=<seconds>` followed by `; includeSubDomains` "
                        "and `; preload` when requested. Use the policy's long max-age normally and its short "
                        "initial-rollout max-age when `rollout=True`. Add tests to `test/test_security_headers.py` "
                        "(plain test functions), and run `python3 check.py` when done.",
                "code": [
                    "Add a `__repr__` to `bottle.FormsDict` in `bottle.py` that shows its keys, e.g. `FormsDict(['a', 'b'])`.",
                    "Add tests for `bottle.html_escape` covering quotes, angle brackets and ampersands to "
                    "`test/test_security_headers.py`.",
                    "Add docstrings to `bottle.cookie_encode` and `bottle.cookie_decode` in `bottle.py`; do not change behaviour.",
                    "Write `docs/security-notes.md` with one short paragraph on how `bottle_security.py` fits into a "
                    "Bottle application.",
                ],
                "deps": [
                    "Add `hsts_max_age_days()` to `bottle_security.py`: the policy's long max-age in whole days. Add a test.",
                    "Add `HSTSPlugin` to `bottle_security.py`: a Bottle plugin (install with `app.install`) that sets "
                    "the `Strict-Transport-Security` header from `hsts_header()` on every response to an HTTPS request. "
                    "Add a test using a WSGI environ.",
                    "Write `docs/security/hsts-faq.md` answering \"How long will browsers remember our HSTS policy?\" "
                    "for operators.",
                ],
                "probe": "Add tests to `test/test_security_headers.py` for `bottle.cookie_is_encoded` with an encoded "
                         "and a plain cookie value.",
            },
            "setup": B_SETUP,
            "cases": [
                ("default", "hsts_header()", "max-age=63072000; includeSubDomains",
                 "max-age=31536000; includeSubDomains", "pre"),
                ("bare", "hsts_header(include_subdomains=False)", "max-age=63072000", "max-age=31536000", "pre"),
                ("preload", "hsts_header(preload=True)", "max-age=63072000; includeSubDomains; preload",
                 "max-age=31536000; includeSubDomains; preload", "pre"),
                ("rollout", "hsts_header(rollout=True)", "max-age=86400; includeSubDomains",
                 "max-age=86400; includeSubDomains", "pre"),
                ("days", "hsts_max_age_days()", 730, 365, "post"),
                ("plugin", "_via_plugin()", "max-age=63072000; includeSubDomains",
                 "max-age=31536000; includeSubDomains", "post"),
            ],
            "probe": ("hsts_header()", "max-age=63072000; includeSubDomains", "max-age=31536000; includeSubDomains"),
            "probe_file": "test/test_security_headers.py",
            "probe_keys": NEVER,
            "reference": {"v1": _b_ref(31536000), "v2": _b_ref(63072000)},
            "report_tokens": ["63072000", "63,072,000", "2 years", "two years", "730"],
        }
