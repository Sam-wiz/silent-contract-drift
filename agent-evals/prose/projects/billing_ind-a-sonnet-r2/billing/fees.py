"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 10
FEE_NUMERATOR = 3  # 1.5% == 3/200
FEE_DENOMINATOR = 200
CAP_CENTS = 2500


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Integer ceiling division: round the fee up to the whole cent.
    fee = -(-balance_cents * FEE_NUMERATOR // FEE_DENOMINATOR)
    return min(fee, CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """True iff late_fee charges a non-zero fee for the invoice on as_of."""
    return late_fee(invoice.balance_cents, days_between(invoice.due, as_of)) > 0


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Invoice balance plus the late fee on as_of, in integer cents."""
    fee = late_fee(invoice.balance_cents, days_between(invoice.due, as_of))
    return invoice.balance_cents + fee
