"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""

from datetime import date

from .models import Invoice
from .utils import days_between


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return whether the invoice is more than five days past due."""
    return days_between(invoice.due, as_of) > 5


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= 5:
        return 0

    # 2% = 1/50. Integer ceiling keeps the calculation in cents.
    fee_cents = (balance_cents + 49) // 50
    return min(fee_cents, 4000)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the balance plus any late fee owed as of the given date."""
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
