"""Flag evaluation engine."""
from .rollout import KILLED, bucket, in_rollout

_REGISTRY = {}


def register(flag):
    _REGISTRY[flag.name] = flag
    return flag


def evaluate(name, user, ctx=None):
    """Evaluate a flag for a user."""
    flag = _REGISTRY.get(name)
    if flag is None or flag.killed or name in KILLED:
        return False
    return in_rollout(name, user, flag.pct)


def bucket_value(flag, user):
    """Stable bucket 0-99 for a (flag, user) pair."""
    return bucket(flag, user)
