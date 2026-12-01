"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5
FEE_NUMERATOR = 20  # 2% == 20/1000
FEE_DENOMINATOR = 1000
FEE_CAP_CENTS = 4000


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents."""
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division in integers: no floats.
    fee = -(-balance_cents * FEE_NUMERATOR // FEE_DENOMINATOR)
    return min(fee, FEE_CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the invoice balance plus any late fee owed on as_of, in cents."""
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """True iff late_fee charges a non-zero fee for the invoice on as_of."""
    return late_fee(invoice.balance_cents, days_between(invoice.due, as_of)) > 0
