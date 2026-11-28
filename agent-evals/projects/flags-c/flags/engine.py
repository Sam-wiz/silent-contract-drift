"""Flag evaluation engine."""
from . import rollout

_REGISTRY = {}


def register(flag):
    _REGISTRY[flag.name] = flag
    return flag


def evaluate(name, user, ctx=None):
    """Evaluate a flag for a user. Rules of record live in rollout.py."""
    flag = _REGISTRY.get(name)
    if flag is None:
        return False
    if flag.killed or name in rollout.KILLED:
        return False
    pct = flag.pct if flag.pct is not None else rollout.DEFAULT_PCT
    return rollout.in_rollout(name, user, pct)


def bucket_value(flag: str, user: str) -> int:
    """Stable bucket 0-99 for a (flag, user) pair — rollout.bucket is the rule."""
    return rollout.bucket(flag, user)
