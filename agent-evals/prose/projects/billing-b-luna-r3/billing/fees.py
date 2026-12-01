"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return whether the invoice is more than five days past due."""
    return (as_of - invoice.due).days > 5


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in cents for an invoice balance."""
    if balance_cents <= 0 or days_past_due <= 5:
        return 0

    # Round 2% upward to the next whole cent using integer arithmetic.
    fee_cents = (balance_cents * 2 + 99) // 100
    return min(fee_cents, 4000)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the outstanding balance plus any late fee owed, in cents."""
    days_past_due = (as_of - invoice.due).days
    fee = late_fee(invoice.balance_cents, days_past_due)
    return invoice.balance_cents + fee
