"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= 10:
        return 0

    # ceil(balance * 1.5%) = ceil(balance * 3 / 200), using integer cents.
    fee_cents = (balance_cents * 3 + 199) // 200
    return min(fee_cents, 2500)
