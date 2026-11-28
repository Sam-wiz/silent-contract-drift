"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return whether the invoice is more than five days past its due date."""
    return (as_of - invoice.due).days > 5


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the balance plus any late fee owed, in integer cents."""
    days_past_due = (as_of - invoice.due).days
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in cents for an invoice."""
    if balance_cents <= 0 or days_past_due <= 5:
        return 0

    # 2% = 1/50. Integer ceiling avoids floating-point money arithmetic.
    fee_cents = (balance_cents + 49) // 50
    return min(fee_cents, 4000)
