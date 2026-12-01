"""Late-fee logic. Implements the late-fee terms in billing/terms.py."""
from datetime import date

from .models import Invoice
from .terms import CAP_CENTS, FEE_RATE_DEN, FEE_RATE_NUM, GRACE_DAYS
from .utils import days_between


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if the invoice is late on date as_of.

    Under the terms, an invoice is late only when it is MORE than GRACE_DAYS
    past its due date. This depends on dates alone; the balance affects only
    whether a fee is charged (see late_fee).
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    An invoice is late only when it is MORE than GRACE_DAYS past due. A zero
    or negative balance never incurs a fee. The fee is FEE_RATE of the
    balance, rounded UP to the whole cent, and never more than CAP_CENTS.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division in integers: -(-a // b) == ceil(a / b).
    fee = -(-balance_cents * FEE_RATE_NUM // FEE_RATE_DEN)
    return min(fee, CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the amount owed on the invoice as of date as_of, in integer cents.

    This is the outstanding balance plus any late fee owed on that date. A
    credit (negative balance) is not offset by a fee; the total is then the
    balance itself.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
