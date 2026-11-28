"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .models import Invoice

CAP_CENTS = 4000


def is_late(invoice: "Invoice", as_of: date) -> bool:
    """True iff the invoice is more than 5 days past its due date on as_of."""
    return (as_of - invoice.due).days > 5


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= 5:
        return 0
    fee = (balance_cents + 49) // 50
    return min(fee, CAP_CENTS)


def statement_total(invoice: "Invoice", as_of: date) -> int:
    """Outstanding balance plus any late fee owed as of as_of, in cents."""
    days_past_due = (as_of - invoice.due).days
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
