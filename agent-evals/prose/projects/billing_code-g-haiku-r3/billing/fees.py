"""Late-fee logic. Implements the late-fee terms in billing/terms.py."""
from datetime import date

from . import terms
from .utils import days_between


def is_late(invoice, as_of: date) -> bool:
    """Return True iff ``invoice`` is late on date ``as_of``.

    An invoice is late only when it is MORE than GRACE_DAYS past its due date.
    """
    return days_between(invoice.due, as_of) > terms.GRACE_DAYS


def statement_total(invoice, as_of: date) -> int:
    """Return the amount owed in integer cents on ``as_of``: the outstanding
    balance plus any late fee owed on that date."""
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - No fee unless the invoice is MORE than GRACE_DAYS past due.
    - No fee on a zero or negative balance.
    - Fee is FEE_RATE of the balance, rounded UP to the whole cent (integer math).
    - Fee never exceeds CAP_CENTS.
    """
    if balance_cents <= 0 or days_past_due <= terms.GRACE_DAYS:
        return 0
    numerator = balance_cents * terms.FEE_RATE_NUM
    fee = (numerator + terms.FEE_RATE_DEN - 1) // terms.FEE_RATE_DEN  # ceiling division
    return min(fee, terms.CAP_CENTS)
