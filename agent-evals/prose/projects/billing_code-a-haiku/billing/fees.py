"""Late-fee logic. Implements the late-fee terms in billing/terms.py."""
from datetime import date

from .models import Invoice
from .terms import CAP_CENTS, FEE_RATE_DEN, FEE_RATE_NUM, GRACE_DAYS
from .utils import days_between


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True iff the invoice is more than GRACE_DAYS past its due date on as_of.

    Lateness depends only on dates; the balance does not affect it.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the amount owed on as_of in integer cents: outstanding balance plus any late fee."""
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - No fee unless the invoice is MORE than GRACE_DAYS past due.
    - No fee for a zero or negative balance.
    - Fee is FEE_RATE of the balance, rounded UP to the whole cent,
      and never more than CAP_CENTS.
    """
    if days_past_due <= GRACE_DAYS or balance_cents <= 0:
        return 0
    # Ceiling division in integers: ceil(balance * num / den).
    fee = -(-balance_cents * FEE_RATE_NUM // FEE_RATE_DEN)
    return min(fee, CAP_CENTS)
