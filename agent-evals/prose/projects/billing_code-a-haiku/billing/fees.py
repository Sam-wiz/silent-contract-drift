"""Late-fee logic. Implements the late-fee terms in billing/terms.py."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from . import terms
from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    An invoice is late only when it is MORE than GRACE_DAYS past due. A zero
    or negative balance never incurs a fee. The fee is FEE_RATE of the
    balance, rounded UP to the whole cent, and never more than CAP_CENTS.
    """
    if balance_cents <= 0 or days_past_due <= terms.GRACE_DAYS:
        return 0
    # Ceiling division in integers: ceil(a / b) == -((-a) // b) for b > 0.
    numerator = balance_cents * terms.FEE_RATE_NUM
    fee = -((-numerator) // terms.FEE_RATE_DEN)
    return min(fee, terms.CAP_CENTS)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if the invoice is late on as_of.

    Lateness follows the grace rule in billing/terms.py: an invoice is late
    only when it is MORE than GRACE_DAYS past its due date. The balance does
    not affect lateness; a zero or negative balance simply never incurs a fee.
    """
    return days_between(invoice.due, as_of) > terms.GRACE_DAYS


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the amount owed on as_of in integer cents: the outstanding
    balance plus any late fee owed on that date.

    The fee is computed from the days past due on as_of, so it is zero
    within the grace period and for zero or negative balances.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
