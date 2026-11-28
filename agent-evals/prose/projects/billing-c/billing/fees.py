"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from .utils import days_between

GRACE_DAYS = 5
MAX_FEE_CENTS = 4000


def is_late(invoice, as_of) -> bool:
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    fee = (balance_cents * 2 + 99) // 100
    return min(fee, MAX_FEE_CENTS)


def statement_total(invoice, as_of) -> int:
    return invoice.balance_cents + late_fee(
        invoice.balance_cents, days_between(invoice.due, as_of)
    )
