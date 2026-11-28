"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""

from datetime import date

from .models import Invoice


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return whether the invoice is more than 10 days past its due date."""
    return (as_of - invoice.due).days > 10


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the balance plus any late fee owed as of the given date."""
    days_past_due = (as_of - invoice.due).days
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= 10:
        return 0

    # 1.5% of integer cents, rounded up to the next whole cent.
    fee_cents = (balance_cents * 15 + 999) // 1000
    return min(fee_cents, 2500)
