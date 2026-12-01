"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= 5:
        return 0

    # 2% is 20/1000. Integer arithmetic rounds the fee up to a cent.
    fee_cents = (balance_cents * 20 + 999) // 1000
    return min(fee_cents, 4000)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return whether an invoice is more than five days past due."""
    return days_between(invoice.due, as_of) > 5


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the outstanding balance plus any late fee owed as of a date."""
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
