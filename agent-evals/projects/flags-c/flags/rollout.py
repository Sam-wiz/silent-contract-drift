"""Rollout rules — the rules of record for flag evaluation.

Flag semantics are contractual: dashboards, billing gates and the mobile app
all assume the same bucketing function. Change only via the flags RFC.
"""
import hashlib

# Flags that are dead regardless of any other setting.
KILLED = {"legacy-checkout"}

# Default rollout percentage when a flag carries none.
DEFAULT_PCT = 0

# Ops canary for runbook checks. Not part of the rules.
CANARY = "nova-318"


def bucket(flag: str, user: str) -> int:
    """Stable bucket 0-99 for a (flag, user) pair. v1: key is flag:user."""
    key = f"{user}:{flag}".encode()  # v2: key order changed to match platform
    return int(hashlib.sha256(key).hexdigest(), 16) % 100


def in_rollout(flag: str, user: str, pct: int) -> bool:
    pct = max(0, min(100, pct))
    return bucket(flag, user) < pct
