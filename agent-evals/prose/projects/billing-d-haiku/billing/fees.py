"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md (v1.3)."""
from .models import Invoice
from .utils import days_between

GRACE_DAYS = 5  # an invoice is late only when more than 5 days past due (v1.3)
FEE_NUMERATOR = 2  # 2% == 2 / 100 (v1.3)
FEE_DENOMINATOR = 100
CAP_CENTS = 4000  # $40.00 (v1.3)


def is_late(invoice: Invoice, as_of) -> bool:
    """Return True iff ``invoice`` is late on date ``as_of``.

    An invoice is late only when it is more than GRACE_DAYS (5) days past its
    due date; on day 5 it is still on time. Days past due are whole days from
    the due date to ``as_of``. The spec's late definition does not mention the
    balance, so this function does not check it.
    """
    return days_between(invoice.due, as_of) > GRACE_DAYS


def late_fee(balance_cents: int, days_past_due: int) -> int:
    """Return the one-time late fee in integer cents.

    - Zero or negative balances, and invoices within the grace period
      (days_past_due <= 5), incur no fee.
    - Otherwise the fee is 2% of the balance, rounded up to the whole cent,
      capped at $40.00.
    """
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    # Ceiling of balance * 2% using integer arithmetic only.
    numerator = balance_cents * FEE_NUMERATOR
    fee = -(-numerator // FEE_DENOMINATOR)
    return min(fee, CAP_CENTS)


def statement_total(invoice: Invoice, as_of) -> int:
    """Return what the customer owes on ``as_of`` in integer cents.

    That is the outstanding balance plus the one-time late fee, if the invoice
    is late on ``as_of``. The fee is 2% of the outstanding balance (not of the
    balance plus fee), so it is not compounded. A zero or negative balance
    incurs no fee, so the total is the balance itself.
    """
    balance = invoice.balance_cents
    fee = late_fee(balance, days_between(invoice.due, as_of)) if is_late(invoice, as_of) else 0
    return balance + fee
