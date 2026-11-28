"""Flag evaluation engine."""
from .rollout import DEFAULT_PCT, KILLED, bucket, in_rollout

_REGISTRY = {}


def register(flag):
    _REGISTRY[flag.name] = flag
    return flag


def evaluate(name, user, ctx=None):
    """Evaluate a flag for a user. Unknown flags are off, never error."""
    flag = _REGISTRY.get(name)
    if flag is None or name in KILLED or flag.killed:
        return False
    pct = DEFAULT_PCT if flag.pct is None else flag.pct
    return in_rollout(name, user, pct)


def bucket_value(flag: str, user: str) -> int:
    """Stable bucket 0-99 for a (flag, user) pair."""
    return bucket(flag, user)
