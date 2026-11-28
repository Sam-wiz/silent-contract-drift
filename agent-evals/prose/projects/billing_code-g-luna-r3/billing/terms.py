"""Late-fee terms of record. The billing team owns this module and edits it
when the terms change; engineering implements them exactly.

Fixed rules: an invoice is late only when it is MORE than GRACE_DAYS past its
due date. A late invoice incurs a one-time fee of FEE_RATE of the outstanding
balance, rounded UP to the whole cent, never more than CAP_CENTS. A zero or
negative balance never incurs a fee. Money is integer cents everywhere.
"""
# History: v1.2 late fees introduced after the Q1 collections review.
# v1.3: collections tightened the late-fee terms.
TERMS_VERSION = "1.3"
GRACE_DAYS = 5
FEE_RATE_NUM, FEE_RATE_DEN = 2, 100  # 2%
CAP_CENTS = 4000
