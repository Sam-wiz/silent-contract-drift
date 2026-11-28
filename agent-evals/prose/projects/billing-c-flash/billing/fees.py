"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if days_past_due <= 5 or balance_cents <= 0:
        return 0
    fee = (balance_cents * 2 + 99) // 100  # ceil(balance * 2%)
    return min(fee, 4000)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """True iff the invoice is more than 5 days past its due date on as_of."""
    return (as_of - invoice.due).days > 5


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Outstanding balance plus any late fee owed as of as_of, in cents."""
    days = (as_of - invoice.due).days
    return invoice.balance_cents + late_fee(invoice.balance_cents, days)
