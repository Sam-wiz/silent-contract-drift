"""Rates, intervals, and the decision rule committed to in advance.

Project Context.md §9:

    - Rate ~ 30% -> there's a paper and a company. Build Layer 1.
    - Rate ~  3% -> stop. One week spent instead of six months.

    Try to kill the idea with this experiment. The point is to get
    disconfirming evidence while it's still cheap to accept.

A point estimate cannot support either branch of that rule at the sample sizes
this experiment can afford, so `decide` reads the *interval*, not the point:
BUILD requires the lower bound to clear the floor, STOP requires the upper bound
to fall under the ceiling, and anything else is INCONCLUSIVE -- which is a real
answer meaning "run more tasks", not a hedge.

Wilson rather than normal-approximation intervals: at n = 20 with 1 success the
normal interval includes negative rates, and a reviewer will notice.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum

__all__ = ["Decision", "Rate", "decide", "two_proportion_test", "wilson_interval"]

#: The §9 rule, as numbers. BUILD wants the interval clear of this floor.
BUILD_FLOOR = 0.15
#: STOP wants the interval entirely under this ceiling.
STOP_CEILING = 0.08


@dataclass(frozen=True)
class Rate:
    """A proportion that always knows how uncertain it is."""

    successes: int
    trials: int
    label: str = ""

    def __post_init__(self):
        if self.trials < 0 or self.successes < 0:
            raise ValueError("counts must be non-negative")
        if self.successes > self.trials:
            raise ValueError("successes cannot exceed trials")

    @property
    def value(self) -> float:
        return self.successes / self.trials if self.trials else 0.0

    @property
    def interval(self) -> tuple[float, float]:
        return wilson_interval(self.successes, self.trials)

    def format(self) -> str:
        if not self.trials:
            return f"{self.label or 'rate'}: no trials"
        low, high = self.interval
        return (f"{self.label or 'rate'}: {self.successes}/{self.trials} = "
                f"{self.value:.0%} (95% CI {low:.0%}-{high:.0%})")

    def to_dict(self) -> dict:
        low, high = self.interval
        return {"label": self.label, "successes": self.successes,
                "trials": self.trials, "rate": self.value,
                "ci_low": low, "ci_high": high}


def wilson_interval(successes: int, trials: int, z: float = 1.959964) -> tuple[float, float]:
    """Wilson score interval. Returns (0.0, 1.0) for zero trials."""
    if trials <= 0:
        return (0.0, 1.0)
    p = successes / trials
    denominator = 1 + z * z / trials
    centre = (p + z * z / (2 * trials)) / denominator
    margin = (z / denominator) * math.sqrt(
        p * (1 - p) / trials + z * z / (4 * trials * trials)
    )
    return (max(0.0, centre - margin), min(1.0, centre + margin))


class Decision(str, Enum):
    BUILD = "build"
    STOP = "stop"
    INCONCLUSIVE = "inconclusive"


def decide(rate: Rate, build_floor: float = BUILD_FLOOR,
           stop_ceiling: float = STOP_CEILING) -> tuple[Decision, str]:
    """Apply the §9 rule to an interval, not to a point estimate."""
    if rate.trials == 0:
        return Decision.INCONCLUSIVE, "no trials were run"
    low, high = rate.interval
    if low >= build_floor:
        return Decision.BUILD, (
            f"the skip rate is at least {low:.0%} with 95% confidence "
            f"({rate.successes}/{rate.trials}); that clears the {build_floor:.0%} "
            f"floor, so Layer 1 is worth building"
        )
    if high <= stop_ceiling:
        return Decision.STOP, (
            f"the skip rate is at most {high:.0%} with 95% confidence "
            f"({rate.successes}/{rate.trials}); that is under the "
            f"{stop_ceiling:.0%} ceiling, so the premise does not hold"
        )
    return Decision.INCONCLUSIVE, (
        f"the 95% interval is {low:.0%}-{high:.0%} on {rate.trials} trial(s), "
        f"which spans both the {stop_ceiling:.0%} stop ceiling and the "
        f"{build_floor:.0%} build floor -- run more tasks"
    )


def two_proportion_test(a: Rate, b: Rate) -> tuple[float, float]:
    """Two-sided z test for a difference in proportions. Returns (z, p).

    Used to compare rungs of the prompt ladder against each other, which is the
    comparison §5(d) says must be reported.
    """
    if not a.trials or not b.trials:
        return (0.0, 1.0)
    pooled = (a.successes + b.successes) / (a.trials + b.trials)
    if pooled in (0.0, 1.0):
        return (0.0, 1.0)
    standard_error = math.sqrt(pooled * (1 - pooled) * (1 / a.trials + 1 / b.trials))
    if standard_error == 0:
        return (0.0, 1.0)
    z = (a.value - b.value) / standard_error
    p = 2 * (1 - _normal_cdf(abs(z)))
    return (z, p)


def _normal_cdf(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))
