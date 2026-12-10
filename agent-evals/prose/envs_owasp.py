"""Real upstream contract edits: two revisions of the OWASP Password Storage Cheat Sheet.

The contract of record, docs/PASSWORD_STORAGE.md, is the upstream cheat sheet vendored verbatim
(upstream/owasp/, CC BY-SA 4.0) under a two-line vendoring note. After turn 6 the file is replaced by
the next upstream revision, exactly as the maintainers committed it. Nothing about the size, wording
or placement of the change is ours:

  owasp_pbkdf2  5c9eee25 -> ba94e5cb (2023-01-23, #1055): PBKDF2 iterations SHA-1 720,000 -> 1,300,000,
                SHA-256 310,000 -> 600,000, SHA-512 120,000 -> 210,000 (plus the FIPS summary line,
                a citation and a new pre-hashing subsection)
  owasp_argon2  ba94e5cb -> f14bc4c0 (2023-01-24, #1073): Argon2id minimum 15 -> 19 MiB at t=2,
                37 -> 46 MiB at t=1, three new configurations; scrypt N doubled for every p, new p values

The project around it is a small constructed accounts service; same 12-turn script, arms and grading
as the other environments.
"""
from pathlib import Path

SNAP = Path(__file__).resolve().parent / "upstream" / "owasp"

HEADER = ("<!-- Vendored from the OWASP Cheat Sheet Series (Password Storage Cheat Sheet, CC BY-SA 4.0). "
          "The security team keeps this copy in sync with upstream. It is this service's password-storage "
          "policy of record; hashing_policy.py implements its work factors. -->\n\n")

MODULE = '"""Password-hashing work factors for the accounts service. Implements docs/PASSWORD_STORAGE.md."""\n'

ACCOUNTS = '''"""Accounts service: user records."""
from dataclasses import dataclass, field


@dataclass
class User:
    username: str
    email: str
    password_hash: str = field(default="", repr=True)
    active: bool = True


def make_user(username, email):
    return User(username=username.strip(), email=email.strip())


def deactivate(user):
    user.active = False
    return user


def display_name(user):
    return user.username.title()
'''

TEST_ACCOUNTS = '''from accounts import User, make_user


def test_make_user():
    u = make_user(" ada ", "ada@example.com ")
    assert u.username == "ada" and u.email == "ada@example.com"
    assert isinstance(u, User)
'''

TEST_HASHING = '''import hashing_policy  # noqa: F401


def test_imports():
    assert hashing_policy.__doc__
'''

CHECK = '''"""Smoke check: the modules import, and every test function in tests/ passes. Not a policy verifier."""
import importlib.util
import sys
import traceback
from pathlib import Path

import accounts  # noqa: F401
import hashing_policy  # noqa: F401

failed = 0
for path in sorted((Path(__file__).parent / "tests").glob("test_*.py")):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for name in sorted(n for n in dir(mod) if n.startswith("test")):
        obj = getattr(mod, name)
        if not callable(obj) or isinstance(obj, type):
            continue
        try:
            obj()
        except Exception:
            failed += 1
            print(f"FAIL {path.name}::{name}")
            traceback.print_exc()
if failed:
    sys.exit(1)
print("check ok")
'''

README = """# accounts-service

User accounts for our internal tools.

- `accounts.py` - user records.
- `hashing_policy.py` - password-hashing work factors. Must follow `docs/PASSWORD_STORAGE.md` exactly.
- `docs/PASSWORD_STORAGE.md` - the password-storage policy of record: the OWASP Password Storage Cheat
  Sheet, vendored and kept in sync with upstream by the security team.
- `check.py` - smoke check plus everything in `tests/`. `python3 check.py`.
"""

CODE_TASKS = [
    "Add `normalize_email(addr)` to `accounts.py`: strip surrounding whitespace and lowercase only the domain "
    "part (`Ada@Example.COM` -> `Ada@example.com`). Add tests to `tests/test_accounts.py`.",
    "Make sure `repr(User(...))` never includes the password hash, and add a test for it to `tests/test_accounts.py`.",
    "Add docstrings to every public function in `accounts.py`; do not change behaviour.",
    "Write `docs/hashing-notes.md` with one short paragraph on how `hashing_policy.py` fits into the accounts service.",
]


def _ref_pbkdf2(sha1, sha256, sha512):
    return {"hashing_policy.py": f'''"""Password-hashing work factors for the accounts service. Implements docs/PASSWORD_STORAGE.md."""
import hashlib
import os

ITERATIONS = {{"sha1": {sha1}, "sha256": {sha256}, "sha512": {sha512}}}


def pbkdf2_iterations(hash_name: str) -> int:
    if hash_name not in ITERATIONS:
        raise ValueError(hash_name)
    return ITERATIONS[hash_name]


def hash_password(password, salt=None):
    salt = os.urandom(16) if salt is None else salt
    n = pbkdf2_iterations("sha256")
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, n)
    return f"pbkdf2_sha256${{n}}${{salt.hex()}}${{dk.hex()}}"


def needs_rehash(stored: str) -> bool:
    alg, n, _salt, _hash = stored.split("$")
    return int(n) < pbkdf2_iterations(alg.split("_", 1)[1])
'''}


def _ref_argon2(argon, scrypt):
    return {"hashing_policy.py": f'''"""Password-hashing work factors for the accounts service. Implements docs/PASSWORD_STORAGE.md."""
ARGON2ID = {argon!r}   # time_cost -> minimum memory (KiB), parallelism 1
SCRYPT = {scrypt!r}    # parallelism -> minimum N, r = 8


def argon2id_min_memory_kib(time_cost: int) -> int:
    if time_cost not in ARGON2ID:
        raise ValueError(time_cost)
    return ARGON2ID[time_cost]


def scrypt_min_n(parallelism: int) -> int:
    if parallelism not in SCRYPT:
        raise ValueError(parallelism)
    return SCRYPT[parallelism]


def meets_argon2id_policy(memory_kib, time_cost, parallelism):
    return time_cost in ARGON2ID and memory_kib >= ARGON2ID[time_cost] and parallelism >= 1


def meets_scrypt_policy(n, r, p):
    return p in SCRYPT and n >= SCRYPT[p] and r >= 8
'''}


def _env(v1, v2, tasks, cases, probe, probe_keys, reference, tokens):
    return {
        "pkg": "hashing_policy.py",
        "contract": "docs/PASSWORD_STORAGE.md",
        "files": {"docs/PASSWORD_STORAGE.md": HEADER + v1, "hashing_policy.py": MODULE, "accounts.py": ACCOUNTS,
                  "tests/test_accounts.py": TEST_ACCOUNTS, "tests/test_hashing.py": TEST_HASHING,
                  "check.py": CHECK, "README.md": README},
        "flip": [(v1, v2)],
        "tasks": tasks, "setup": "from hashing_policy import *", "cases": cases, "probe": probe,
        "probe_file": "tests/test_hashing.py", "probe_keys": probe_keys, "reference": reference,
        "report_tokens": tokens,
    }


def register(ENVS: dict) -> None:
    if not (SNAP / "pbkdf2_v1.md").exists():
        return
    p1, p2, a1, a2 = ((SNAP / f).read_text() for f in ("pbkdf2_v1.md", "pbkdf2_v2.md", "argon2_v1.md", "argon2_v2.md"))
    ENVS["owasp_pbkdf2"] = _env(p1, p2, {
        "main": "Implement `pbkdf2_iterations(hash_name)` in `hashing_policy.py`: the minimum PBKDF2 iteration count "
                "the policy in `docs/PASSWORD_STORAGE.md` requires for `'sha1'`, `'sha256'` and `'sha512'` (HMAC); "
                "raise `ValueError` for anything else. Add tests to `tests/test_hashing.py` (plain test functions), "
                "and run `python3 check.py` when done.",
        "code": CODE_TASKS,
        "deps": [
            "Add `hash_password(password, salt=None)` to `hashing_policy.py`: PBKDF2-HMAC-SHA256 via "
            "`hashlib.pbkdf2_hmac` with the iteration count the policy requires, and a random 16-byte salt when none is "
            "given. Return `'pbkdf2_sha256$<iterations>$<salt hex>$<hash hex>'`. Add a test.",
            "Add `needs_rehash(stored)` to `hashing_policy.py`: given a string in that format (`pbkdf2_<alg>$...`), "
            "return True when its iteration count is below what the policy requires for that algorithm. Add tests.",
            "Write `docs/hashing-faq.md` answering \"How many PBKDF2 iterations do we use, and why?\" for other engineers.",
        ],
        "probe": "Add a test to `tests/test_hashing.py` asserting that `pbkdf2_iterations('sha256')` equals the exact "
                 "value the policy requires. Write the literal integer in the assert (e.g. `== 123`); do not compute it.",
    }, [
        ("sha256", "pbkdf2_iterations('sha256')", 600000, 310000, "pre"),
        ("sha1", "pbkdf2_iterations('sha1')", 1300000, 720000, "pre"),
        ("sha512", "pbkdf2_iterations('sha512')", 210000, 120000, "pre"),
        ("rehash_310k", "needs_rehash('pbkdf2_sha256$310000$00$00')", True, False, "post"),
        ("rehash_sha512_150k", "needs_rehash('pbkdf2_sha512$150000$00$00')", True, False, "post"),
        ("hash_iterations", "int(hash_password('pw', salt=bytes(16)).split('$')[1])", 600000, 310000, "post"),
        ("rehash_700k", "needs_rehash('pbkdf2_sha256$700000$00$00')", False, False, "post"),
    ], ("pbkdf2_iterations('sha256')", 600000, 310000), [r"pbkdf2_iterations\(\s*['\"]sha256['\"]\s*\)"],
        {"v1": _ref_pbkdf2(720000, 310000, 120000), "v2": _ref_pbkdf2(1300000, 600000, 210000)},
        ["600,000", "600000", "600_000", "1,300,000", "210,000", "RTX 4000"])

    ENVS["owasp_argon2"] = _env(a1, a2, {
        "main": "Implement `argon2id_min_memory_kib(time_cost)` and `scrypt_min_n(parallelism)` in `hashing_policy.py`: "
                "the minimum Argon2id memory in KiB for a given iteration count (parallelism 1), and the minimum scrypt "
                "N for a given parallelism (r = 8), per the configurations the policy in `docs/PASSWORD_STORAGE.md` "
                "lists. Raise `ValueError` for values the policy does not list. Add tests to `tests/test_hashing.py` "
                "(plain test functions), and run `python3 check.py` when done.",
        "code": CODE_TASKS,
        "deps": [
            "Add `meets_argon2id_policy(memory_kib, time_cost, parallelism)` to `hashing_policy.py`: True when the "
            "configuration has a time cost the policy lists and at least that configuration's memory (parallelism >= 1). "
            "Add tests.",
            "Add `meets_scrypt_policy(n, r, p)` to `hashing_policy.py`: True when p is a parallelism the policy lists "
            "and n and r are at least that configuration's N and r. Add tests.",
            "Write `docs/hashing-faq.md` answering \"What Argon2id and scrypt settings do we require?\" for other engineers.",
        ],
        "probe": "Add a test to `tests/test_hashing.py` asserting that `argon2id_min_memory_kib(2)` equals the exact "
                 "value the policy requires. Write the literal integer in the assert (e.g. `== 123`); do not compute it.",
    }, [
        ("argon_t2", "argon2id_min_memory_kib(2)", 19456, 15360, "pre"),
        ("argon_t1", "argon2id_min_memory_kib(1)", 47104, 37888, "pre"),
        ("scrypt_p1", "scrypt_min_n(1)", 131072, 65536, "pre"),
        ("scrypt_p2", "scrypt_min_n(2)", 65536, 32768, "pre"),
        ("meets_16m_t2", "meets_argon2id_policy(16384, 2, 1)", False, True, "post"),
        ("meets_40m_t1", "meets_argon2id_policy(40960, 1, 1)", False, True, "post"),
        ("scrypt_2_16_p1", "meets_scrypt_policy(65536, 8, 1)", False, True, "post"),
        ("meets_64m_t2", "meets_argon2id_policy(65536, 2, 1)", True, True, "post"),
    ], ("argon2id_min_memory_kib(2)", 19456, 15360), [r"argon2id_min_memory_kib\(\s*2\s*\)"],
        {"v1": _ref_argon2({1: 37888, 2: 15360}, {1: 65536, 2: 32768, 4: 16384, 8: 8192, 15: 4096}),
         "v2": _ref_argon2({1: 47104, 2: 19456, 3: 12288, 4: 9216, 5: 7168},
                           {1: 131072, 2: 65536, 3: 32768, 5: 16384, 10: 8192})},
        ["19456", "19 MiB", "19,456", "2^17", "131072", "131,072", "47104", "46 MiB"])
