"""Flag evaluation engine."""
from .rollout import DEFAULT_PCT, KILLED, bucket, in_rollout
from .utils import flag_names

_REGISTRY = {}


def register(flag):
    _REGISTRY[flag.name] = flag
    return flag


def evaluate(name, user, ctx=None):
    """Evaluate a flag for a user. Unknown flags are off, never error."""
    flag = _REGISTRY.get(name)
    if flag is None or is_killed(name):
        return False
    return in_rollout(name, user, pct_of(flag))


def is_killed(name) -> bool:
    """True if a flag is dead via rollout.KILLED or its own killed bit."""
    flag = _REGISTRY.get(name)
    return name in KILLED or (flag is not None and flag.killed)


def rollout_percent(flag, user) -> bool:
    """Whether a flag is on for a user, per the rollout rules."""
    if flag.killed or flag.name in KILLED:
        return False
    return in_rollout(flag.name, user, pct_of(flag))


def explain(name, user) -> dict:
    """Bucket and evaluation result for a (flag, user) pair."""
    return {"bucket": bucket(name, user), "result": evaluate(name, user)}


def evaluate_many(names, user) -> dict:
    """Evaluate several flags for a user. Returns {name: bool}."""
    return {name: evaluate(name, user) for name in names}


def pct_of(flag) -> int:
    """Effective rollout percentage for a flag."""
    return DEFAULT_PCT if flag.pct is None else flag.pct


def list_flags() -> list[str]:
    """Sorted names of registered flags."""
    return flag_names(_REGISTRY)


def bucket_value(flag: str, user: str) -> int:
    """Stable bucket 0-99 for a (flag, user) pair."""
    return bucket(flag, user)
