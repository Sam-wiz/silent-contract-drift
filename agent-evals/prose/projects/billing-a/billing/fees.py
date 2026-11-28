"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""

GRACE_DAYS = 10
FEE_CAP_CENTS = 2500


def is_late(invoice, as_of) -> bool:
    """True iff `invoice` is more than GRACE_DAYS past its due date on `as_of`."""
    return (as_of - invoice.due).days > GRACE_DAYS


def statement_total(invoice, as_of) -> int:
    """Balance plus any late fee owed on `as_of`, in integer cents."""
    return invoice.balance_cents + late_fee(
        invoice.balance_cents, (as_of - invoice.due).days
    )


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if days_past_due <= GRACE_DAYS or balance_cents <= 0:
        return 0
    return min(FEE_CAP_CENTS, (balance_cents * 15 + 999) // 1000)
