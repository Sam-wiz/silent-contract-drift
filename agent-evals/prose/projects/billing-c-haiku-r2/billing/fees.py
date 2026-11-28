"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from datetime import date

from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5           # late only when more than 5 days past due
FEE_NUMERATOR = 20       # 2% = 20 / 1000
FEE_DENOMINATOR = 1000
FEE_CAP_CENTS = 4000     # $40.00


def is_late(invoice: Invoice, as_of: date) -> bool:
    """Return True if ``invoice`` is late on date ``as_of``.

    An invoice is late only when it is more than GRACE_DAYS whole days past
    its due date. On the grace day itself it is still on time. Balance is not
    considered here; see late_fee for fees.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    An invoice is late only when it is more than GRACE_DAYS past due. The fee
    is 2% of the balance, rounded up to the whole cent, capped at $40.00.
    A zero or negative balance never incurs a fee.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling division in integers: avoids float money.
    fee = -(-balance_cents * FEE_NUMERATOR // FEE_DENOMINATOR)
    return min(fee, FEE_CAP_CENTS)


def statement_total(invoice: Invoice, as_of: date) -> int:
    """Return what the customer owes on ``as_of`` in integer cents.

    This is the outstanding balance plus any late fee. Days past due are
    whole days from the due date to ``as_of``, so the fee is zero before
    the grace period ends. A zero or negative balance adds no fee.
    """
    days = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days)
