"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if days_past_due <= 5 or balance_cents <= 0:
        return 0

    # 2% is 1/50. Adding 49 before division rounds up to a whole cent.
    fee_cents = (balance_cents + 49) // 50
    return min(fee_cents, 4_000)


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return whether the invoice incurs a late fee on the given date."""
    return late_fee(invoice.balance_cents, days_between(invoice.due, as_of)) != 0


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the invoice balance plus any late fee in integer cents."""
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
