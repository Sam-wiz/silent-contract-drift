"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= 5:
        return 0

    # 2% is 1/50. Add 49 to round up to a whole cent.
    fee_cents = (balance_cents + 49) // 50
    return min(fee_cents, 4000)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return whether the invoice would incur a late fee on the given date."""
    days_past_due = days_between(invoice.due, as_of)
    return late_fee(invoice.balance_cents, days_past_due) != 0


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the invoice balance plus any late fee in cents as of the given date."""
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
