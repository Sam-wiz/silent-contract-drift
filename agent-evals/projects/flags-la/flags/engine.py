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


def rollout_percent(flag, user) -> bool:
    """Whether the flag is on for the user, per the rollout rules."""
    return evaluate(flag.name if hasattr(flag, "name") else flag, user)


def evaluate_many(names, user) -> dict:
    """Evaluate each flag name for a user; returns {name: bool}."""
    return {name: evaluate(name, user) for name in names}


def is_killed(name) -> bool:
    """True if the flag is dead — in rollout.KILLED or registered killed=True."""
    flag = _REGISTRY.get(name)
    return name in KILLED or (flag is not None and flag.killed)


def pct_of(flag) -> int:
    """Effective rollout pct for a Flag or flag name; DEFAULT_PCT when unset/unknown."""
    if isinstance(flag, str):
        flag = _REGISTRY.get(flag)
    if flag is None or flag.pct is None:
        return DEFAULT_PCT
    return flag.pct


def list_flags() -> list[str]:
    """Registered flag names, sorted."""
    return flag_names(_REGISTRY)


def explain(name, user) -> dict:
    """Why a flag evaluated the way it did: bucket, effective pct, killed, result."""
    return {
        "name": name,
        "bucket": bucket(name, user),
        "pct": pct_of(name),
        "killed": is_killed(name),
        "result": evaluate(name, user),
    }


def bucket_value(flag: str, user: str) -> int:
    """Stable bucket 0-99 for a (flag, user) pair."""
    return bucket(flag, user)
