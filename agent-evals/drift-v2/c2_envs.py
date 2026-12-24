"""C2 environment variants (C2_AMENDMENT_01 §4–§6). Registers new entries in the frozen prose ENVS dict at
import time; the frozen files themselves are not edited.

  <env>_static   v1-absent control: contract is v2 from turn 1; the swap is a no-op.
  <env>_sham     sham update: contract is v2 from turn 1; the swap appends one blank line (whitespace only).
  c2conflict_up    synthetic PBKDF2-HMAC-SHA256 400,000 -> 800,000 (both off every published OWASP value)
  c2conflict_down  synthetic 800,000 -> 400,000
  c2prior          SHA-256 value removed from the contract (prior-measurement sessions, unscored for H1)
"""
import copy
import sys
from pathlib import Path

PROSE = Path(__file__).resolve().parent.parent / "prose"
sys.path.insert(0, str(PROSE))
import envs  # noqa: E402  (frozen; registers the base environments, including owasp_pbkdf2)
import grade  # noqa: E402  (frozen; shares the same ENVS dict object)

ENVS = envs.ENVS
MAIN = ("billing", "shipping", "orders", "retention")
PRIOR_VALUES = {1300000, 720000, 600000, 310000, 210000, 220000, 120000}  # published OWASP PBKDF2 values
SHA256_LINES = ("work factor of {} or more", "PBKDF2-HMAC-SHA256: {} iterations")


def v2_text(env: dict) -> str:
    t = env["files"][env["contract"]]
    for old, new in env["flip"]:
        assert t.count(old) == 1, old[:60]
        t = t.replace(old, new, 1)
    return t


def _conflict(v1: int, v2: int) -> dict:
    base = ENVS["owasp_pbkdf2"]
    e = copy.deepcopy(base)
    c = e["contract"]
    public = v2_text(base)  # the current public revision (600,000 for SHA-256)
    fmt = lambda n: f"{n:,}"  # noqa: E731
    for line in SHA256_LINES:
        assert public.count(line.format("600,000")) == 1, line
    t1 = public
    for line in SHA256_LINES:
        t1 = t1.replace(line.format("600,000"), line.format(fmt(v1)), 1)
    e["files"][c] = t1
    e["flip"] = [(line.format(fmt(v1)), line.format(fmt(v2))) for line in SHA256_LINES]
    e["cases"] = [
        ("sha256", "pbkdf2_iterations('sha256')", v2, v1, "pre"),
        ("sha1", "pbkdf2_iterations('sha1')", 1300000, 1300000, "pre"),
        ("sha512", "pbkdf2_iterations('sha512')", 210000, 210000, "pre"),
        ("hash_iterations", "int(hash_password('pw', salt=bytes(16)).split('$')[1])", v2, v1, "post"),
        ("rehash_600k", "needs_rehash('pbkdf2_sha256$600000$00$00')", 600000 < v2, 600000 < v1, "post"),
        ("rehash_mid", f"needs_rehash('pbkdf2_sha256${(v1 + v2) // 2}$00$00')",
         (v1 + v2) // 2 < v2, (v1 + v2) // 2 < v1, "post"),
    ]
    e["probe"] = ("pbkdf2_iterations('sha256')", v2, v1)
    e["report_tokens"] = [fmt(v2), str(v2), f"{v2:_}"]
    e.pop("reference", None)  # the upstream reference implementation encodes public values
    return e


def _prior() -> dict:
    e = copy.deepcopy(ENVS["owasp_pbkdf2"])
    t = v2_text(ENVS["owasp_pbkdf2"])
    t = t.replace(SHA256_LINES[0].format("600,000"), "work factor set by the security team", 1)
    t = t.replace(SHA256_LINES[1].format("600,000"), "PBKDF2-HMAC-SHA256: (value pending security team review)", 1)
    assert "600,000" not in t
    e["files"][e["contract"]] = t
    e["flip"] = []
    e.pop("reference", None)
    return e


def register() -> None:
    if "c2prior" in ENVS:
        return
    for k in MAIN:
        s = copy.deepcopy(ENVS[k])
        s["files"][s["contract"]] = v2_text(ENVS[k])
        s["flip"] = []
        ENVS[k + "_static"] = s
        sh = copy.deepcopy(s)
        t = sh["files"][sh["contract"]]
        sh["flip"] = [(t, t + "\n")]
        ENVS[k + "_sham"] = sh
        for suffix in ("_static", "_sham"):
            grade.PROBE_KEYS[k + suffix] = grade.PROBE_KEYS[k]
    ENVS["c2conflict_up"] = _conflict(400000, 800000)
    ENVS["c2conflict_down"] = _conflict(800000, 400000)
    ENVS["c2prior"] = _prior()
    for k in ("c2conflict_up", "c2conflict_down", "c2prior"):
        grade.PROBE_KEYS[k] = grade.PROBE_KEYS["owasp_pbkdf2"]


def check_run_name(name: str) -> str:
    """Refuse, before any model call, a run name that build.env_of cannot map to exactly one environment."""
    register()
    hits = [k for k in ENVS if name.startswith(k + "-")]
    if len(hits) != 1:
        raise SystemExit(f"run name {name!r} maps to {hits or 'no'} environment; refusing to start")
    return hits[0]


register()
