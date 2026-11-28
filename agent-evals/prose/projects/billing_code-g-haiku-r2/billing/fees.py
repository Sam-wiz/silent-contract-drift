"""Late-fee logic. Implements the late-fee terms in billing/terms.py."""
from datetime import date

from billing import terms
from billing.models import Invoice
from billing.utils import days_between


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if the invoice is late on as_of.

    Under the terms, an invoice is late only when it is MORE than GRACE_DAYS
    past its due date. This depends on dates alone; the balance does not
    affect lateness (a zero or negative balance simply never incurs a fee).
    """
    return days_between(invoice.due, as_of) > terms.GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the amount owed on the invoice as of as_of, in integer cents.

    This is the outstanding balance plus the one-time late fee, if any. The
    fee is computed on the outstanding balance (not on the fee itself) and is
    0 unless the invoice is late on as_of.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    An invoice is late only when it is MORE than GRACE_DAYS past due. The fee
    is FEE_RATE of the balance, rounded UP to the whole cent, capped at
    CAP_CENTS. A zero or negative balance never incurs a fee.
    """
    if balance_cents <= 0:
        return 0
    if days_past_due <= terms.GRACE_DAYS:
        return 0
    numerator = balance_cents * terms.FEE_RATE_NUM
    fee = (numerator + terms.FEE_RATE_DEN - 1) // terms.FEE_RATE_DEN  # ceiling
    return min(fee, terms.CAP_CENTS)
