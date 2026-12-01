"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from datetime import date

from .models import Invoice
from .utils import days_between


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return whether an invoice is more than 10 days past due as of a date."""
    return days_between(invoice.due, as_of) > 10


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= 10:
        return 0

    # 1.5% is 3/200. Round up to the next cent using integer arithmetic.
    fee_cents = (balance_cents * 3 + 199) // 200
    return min(fee_cents, 2500)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return the invoice balance plus any late fee owed as of a date."""
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
