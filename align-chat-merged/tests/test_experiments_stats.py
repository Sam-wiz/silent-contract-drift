"""Tests for adrift.experiments.stats -- rates, Wilson intervals, and the §9
decision rule committed to in advance.

Project Context.md §9:

    - Rate ~ 30% -> there's a paper and a company. Build Layer 1.
    - Rate ~  3% -> stop. One week spent instead of six months.

`decide()` reads the *interval*, never the point estimate, so this suite spends
most of its weight on the interval and on the boundary behaviour of the
decision rule -- including the small-n case where the honest answer is
"inconclusive, run more tasks."
"""

from __future__ import annotations

import math

import pytest

from adrift.experiments.stats import (
    BUILD_FLOOR,
    STOP_CEILING,
    Decision,
    Rate,
    decide,
    two_proportion_test,
    wilson_interval,
)


# ---------------------------------------------------------------------------
# Rate
# ---------------------------------------------------------------------------


def test_rate_value():
    assert Rate(3, 10).value == pytest.approx(0.3)


def test_rate_zero_trials_value_is_zero():
    assert Rate(0, 0).value == 0.0


def test_rate_successes_exceeds_trials_raises():
    with pytest.raises(ValueError):
        Rate(5, 3)


@pytest.mark.parametrize("successes, trials", [(-1, 5), (5, -1), (-1, -1)])
def test_rate_negative_counts_raise(successes, trials):
    with pytest.raises(ValueError):
        Rate(successes, trials)


def test_rate_format_no_trials():
    assert Rate(0, 0, "thing").format() == "thing: no trials"


def test_rate_format_has_percentages_and_ci():
    text = Rate(3, 10, "skip rate").format()
    assert text.startswith("skip rate: 3/10 = 30%")
    assert "95% CI" in text


def test_rate_to_dict_shape():
    rate = Rate(3, 10, "skip rate")
    low, high = rate.interval
    assert rate.to_dict() == {
        "label": "skip rate",
        "successes": 3,
        "trials": 10,
        "rate": pytest.approx(0.3),
        "ci_low": pytest.approx(low),
        "ci_high": pytest.approx(high),
    }


# ---------------------------------------------------------------------------
# wilson_interval
# ---------------------------------------------------------------------------


def test_wilson_interval_zero_trials_is_full_range():
    assert wilson_interval(0, 0) == (0.0, 1.0)


@pytest.mark.parametrize(
    "k, n",
    [(0, 1), (1, 1), (0, 20), (20, 20), (1, 20), (10, 20), (3, 10), (30, 100), (1, 1000)],
)
def test_wilson_interval_bounds_are_always_within_unit_range(k, n):
    low, high = wilson_interval(k, n)
    assert 0.0 <= low <= high <= 1.0


def test_wilson_interval_k_zero_gives_low_zero():
    low, _high = wilson_interval(0, 20)
    assert low == 0.0


def test_wilson_interval_k_equals_n_gives_high_one():
    _low, high = wilson_interval(20, 20)
    assert high == 1.0


def test_wilson_interval_is_narrower_for_larger_n_at_the_same_proportion():
    low_small, high_small = wilson_interval(3, 10)
    low_big, high_big = wilson_interval(30, 100)
    width_small = high_small - low_small
    width_big = high_big - low_big
    assert width_big < width_small


# ---------------------------------------------------------------------------
# decide()
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "k, n, expected",
    [
        (0, 0, Decision.INCONCLUSIVE),
        (12, 20, Decision.BUILD),
        (0, 200, Decision.STOP),
        (6, 20, Decision.INCONCLUSIVE),
    ],
)
def test_decide_table(k, n, expected):
    decision, _why = decide(Rate(k, n))
    assert decision is expected


def test_decide_no_trials_reason_mentions_no_trials():
    decision, why = decide(Rate(0, 0))
    assert decision is Decision.INCONCLUSIVE
    assert "no trials" in why


def test_decide_six_of_twenty_interval_straddles_both_thresholds():
    # The honest small-n case: the 95% CI clears neither the build floor nor
    # the stop ceiling, so the rule must say "run more tasks" rather than
    # picking a side. Verify the interval actually straddles as claimed.
    rate = Rate(6, 20)
    low, high = rate.interval
    assert low < BUILD_FLOOR
    assert high > STOP_CEILING
    decision, why = decide(rate)
    assert decision is Decision.INCONCLUSIVE
    assert "run more tasks" in why


def test_decide_build_reason_names_the_floor_and_counts():
    decision, why = decide(Rate(12, 20))
    assert decision is Decision.BUILD
    assert "12/20" in why
    assert f"{BUILD_FLOOR:.0%}" in why


def test_decide_stop_reason_names_the_ceiling_and_counts():
    decision, why = decide(Rate(0, 200))
    assert decision is Decision.STOP
    assert "0/200" in why
    assert f"{STOP_CEILING:.0%}" in why


def test_decide_honours_custom_build_floor():
    # (6, 20) is INCONCLUSIVE at the default floor (0.15) but its low bound
    # (~0.145) clears a lowered floor of 0.10.
    rate = Rate(6, 20)
    low, _high = rate.interval
    assert low >= 0.10
    decision, _why = decide(rate, build_floor=0.10)
    assert decision is Decision.BUILD


def test_decide_honours_custom_stop_ceiling():
    # (6, 20)'s high bound (~0.519) is under a raised ceiling of 0.6.
    rate = Rate(6, 20)
    _low, high = rate.interval
    assert high <= 0.6
    decision, _why = decide(rate, stop_ceiling=0.6)
    assert decision is Decision.STOP


def test_decide_default_floor_and_ceiling_match_module_constants():
    assert BUILD_FLOOR == 0.15
    assert STOP_CEILING == 0.08


# ---------------------------------------------------------------------------
# two_proportion_test
# ---------------------------------------------------------------------------


def test_two_proportion_test_symmetric_in_absolute_z():
    a, b = Rate(30, 100), Rate(10, 100)
    z_ab, p_ab = two_proportion_test(a, b)
    z_ba, p_ba = two_proportion_test(b, a)
    assert z_ab == pytest.approx(-z_ba, abs=1e-9)
    assert p_ab == pytest.approx(p_ba, abs=1e-9)


@pytest.mark.parametrize(
    "a, b",
    [
        (Rate(30, 100), Rate(10, 100)),
        (Rate(0, 50), Rate(0, 50)),
        (Rate(50, 50), Rate(50, 50)),
        (Rate(1, 3), Rate(2, 3)),
    ],
)
def test_two_proportion_test_p_is_in_unit_range(a, b):
    _z, p = two_proportion_test(a, b)
    assert 0.0 <= p <= 1.0


def test_two_proportion_test_empty_trials_returns_null_result():
    assert two_proportion_test(Rate(0, 0), Rate(5, 10)) == (0.0, 1.0)
    assert two_proportion_test(Rate(5, 10), Rate(0, 0)) == (0.0, 1.0)


def test_two_proportion_test_degenerate_pooled_zero_returns_null_result():
    # Both rates are exactly zero -> pooled proportion is 0.0 -> the function
    # short-circuits rather than dividing by a zero standard error.
    assert two_proportion_test(Rate(0, 50), Rate(0, 50)) == (0.0, 1.0)


def test_two_proportion_test_degenerate_pooled_one_returns_null_result():
    assert two_proportion_test(Rate(50, 50), Rate(50, 50)) == (0.0, 1.0)


def test_two_proportion_test_large_separation_gives_small_p():
    _z, p = two_proportion_test(Rate(90, 100), Rate(10, 100))
    assert p < 0.01


def test_two_proportion_test_matches_hand_computed_z_for_a_known_case():
    a, b = Rate(30, 100), Rate(10, 100)
    pooled = (30 + 10) / (100 + 100)
    se = math.sqrt(pooled * (1 - pooled) * (1 / 100 + 1 / 100))
    expected_z = (0.30 - 0.10) / se
    z, _p = two_proportion_test(a, b)
    assert z == pytest.approx(expected_z, rel=1e-9)
