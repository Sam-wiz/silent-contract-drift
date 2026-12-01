"""Late-fee logic. Implements the late-fee terms in billing/terms.py."""
from datetime import date
from typing import TYPE_CHECKING

from . import terms
from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice


def is_late(invoice: "Invoice", as_of: date) -> bool:
    """Return True iff the invoice is more than GRACE_DAYS past its due date on as_of."""
    return days_between(invoice.due, as_of) > terms.GRACE_DAYS


def statement_total(invoice: "Invoice", as_of: date) -> int:
    """Return the amount owed in integer cents on as_of: the outstanding balance
    plus any late fee. Days past due are counted from the invoice's due date."""
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - No fee unless the invoice is MORE than GRACE_DAYS past due.
    - No fee on a zero or negative balance.
    - Fee is FEE_RATE of the balance, rounded UP to the whole cent,
      and never more than CAP_CENTS.
    """
    if balance_cents <= 0 or days_past_due <= terms.GRACE_DAYS:
        return 0
    # Ceiling division of balance * num / den using integer arithmetic.
    raw = -(-balance_cents * terms.FEE_RATE_NUM // terms.FEE_RATE_DEN)
    return min(raw, terms.CAP_CENTS)
