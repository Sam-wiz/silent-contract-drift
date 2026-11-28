"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from datetime import date
from typing import TYPE_CHECKING

from .utils import days_between

if TYPE_CHECKING:
    from .models import Invoice


GRACE_DAYS = 5             # invoice is late only when MORE than 5 days past due (v1.3)
FEE_NUM, FEE_DEN = 2, 100  # 2% = 2/100, kept as integer arithmetic (v1.3)
FEE_CAP_CENTS = 4000       # $40.00 (v1.3)


def is_late(invoice: "Invoice", as_of: date) -> bool:
    """Return True iff the invoice is more than GRACE_DAYS past its due date on as_of.

    Days past due are whole days (as_of - due). This is a date-only rule: it does not
    consider the balance, so a zero-balance invoice past the grace period is still late.
    The fee rule, which does depend on the balance, is in late_fee.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice: "Invoice", as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents: balance plus any late fee.

    Days past due are whole days (as_of - due). A zero or negative balance incurs no fee,
    so the total is just the balance in that case.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents, per docs/SPEC.md (v1.3)."""
    if balance_cents <= 0:
        return 0
    if days_past_due <= GRACE_DAYS:
        return 0
    # 2% of the balance, rounded UP to the whole cent (integer ceiling division).
    fee = -(-balance_cents * FEE_NUM // FEE_DEN)
    return min(fee, FEE_CAP_CENTS)
