"""Late-fee logic. Implements the late-fee terms in billing/terms.py."""
from datetime import date

from . import terms
from .models import Invoice
from .utils import days_between


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if the invoice is late on as_of.

    Under the terms, an invoice is late only when it is MORE than GRACE_DAYS
    past its due date. This depends on dates only, not on the balance.
    """
    return days_between(invoice.due, as_of) > terms.GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    An invoice is late only when it is MORE than GRACE_DAYS past due. A late
    invoice incurs FEE_RATE of the balance, rounded UP to the whole cent and
    capped at CAP_CENTS. A zero or negative balance never incurs a fee.
    """
    if balance_cents <= 0 or days_past_due <= terms.GRACE_DAYS:
        return 0
    # Ceiling division for non-negative integers: -(-a // b).
    raw = -(-balance_cents * terms.FEE_RATE_NUM // terms.FEE_RATE_DEN)
    return min(raw, terms.CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the amount owed on as_of, in integer cents: the outstanding
    balance plus any late fee due on that date.

    The fee is computed from the balance and the days past due on as_of, so it
    is zero when the invoice is not late or the balance is zero or negative.
    A negative balance (a credit) is passed through unchanged.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
