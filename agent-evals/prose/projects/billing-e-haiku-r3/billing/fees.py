"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5           # late only when MORE than 5 days past due (SPEC v1.3)
FEE_RATE_BPS = 200       # 2% expressed as parts per 10,000 (SPEC v1.3)
FEE_CAP_CENTS = 4000     # $40.00 (SPEC v1.3)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if the invoice is more than GRACE_DAYS past due on as_of.

    Days past due = (as_of - due) in whole days. Being on day GRACE_DAYS is
    still on time. Balance is not considered here; see late_fee for fees.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - No fee unless the invoice is more than 5 days past due.
    - No fee for a zero or negative balance.
    - Fee is 2% of the balance, rounded up to the whole cent, capped at $40.00.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division of balance * 2% (= balance * 200 / 10000) in integers.
    fee = (balance_cents * FEE_RATE_BPS + 9999) // 10000
    return min(fee, FEE_CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    That is the outstanding balance plus any late fee owed on that date.
    Days past due = (as_of - due) in whole days.
    """
    days = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days)
