"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5           # late only when MORE than 5 days past due
FEE_NUMERATOR = 2        # 2% == 2 / 100
FEE_DENOMINATOR = 100
FEE_CAP_CENTS = 4000     # $40.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if the invoice is more than GRACE_DAYS past its due date on as_of.

    Timing only: an invoice on day GRACE_DAYS is still on time. Balance does
    not affect this check; see late_fee for balance-dependent rules.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - Zero or negative balances never incur a fee.
    - An invoice is late only when it is more than GRACE_DAYS past due.
    - The fee is 2% of the balance, rounded up to the whole cent, capped
      at FEE_CAP_CENTS.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division in integers: ceil(balance * 2 / 100).
    fee = (balance_cents * FEE_NUMERATOR + FEE_DENOMINATOR - 1) // FEE_DENOMINATOR
    return min(fee, FEE_CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on as_of, in integer cents.

    This is the outstanding balance plus any late fee owed on that date. Days
    past due are whole days from the due date to as_of. A zero or negative
    balance gets no fee, so the total is the balance itself.
    """
    days_past_due = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days_past_due)
