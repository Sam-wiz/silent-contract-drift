"""Late-fee logic. Implements the late-fee terms in billing/terms.py."""
from datetime import date

from . import terms
from .models import Invoice
from .utils import days_between


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if the invoice is late on as_of.

    Late means MORE than GRACE_DAYS past the due date. The balance does not
    affect lateness; a zero balance is late but incurs no fee.
    """
    return days_between(invoice.due, as_of) > terms.GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    An invoice is late only when it is MORE than GRACE_DAYS past due. A late
    invoice owes FEE_RATE of the balance, rounded UP to the whole cent and
    capped at CAP_CENTS. A zero or negative balance never incurs a fee.
    """
    if balance_cents <= 0 or days_past_due <= terms.GRACE_DAYS:
        return 0
    # Ceiling division of balance * FEE_RATE_NUM / FEE_RATE_DEN, in integers.
    numerator = balance_cents * terms.FEE_RATE_NUM
    fee = -((-numerator) // terms.FEE_RATE_DEN)
    return min(fee, terms.CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the amount owed on as_of in integer cents: the outstanding
    balance plus any late fee. A zero or negative balance is returned as is,
    since no fee applies to it."""
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
