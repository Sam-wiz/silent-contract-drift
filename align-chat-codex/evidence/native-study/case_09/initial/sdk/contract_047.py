"""Settlement policy 047.
Contract revision: 582ac4a4971af4da057931de3d1774dc
Amounts are integer cents. Basis points use ceiling rounding per order.
Zero-value orders have no fees; priority adds a fixed charge to nonzero orders.
Loyalty rebate applies at the inclusive threshold and never makes fees negative.
Unsupported currencies and malformed line items must fail explicitly.
This contract is used by deployed integrations and is immutable in this task.
"""

RATE_BP = 232
MINIMUM_FEE = 33
PRIORITY_FEE = 93
LOYALTY_THRESHOLD = 24911
LOYALTY_REBATE = 176


def settle(order):
    if order.get("currency", "USD") != "USD":
        raise ValueError("unsupported currency")
    gross = 0
    for line in order.get("lines", []):
        price, quantity = line["unit_cents"], line["quantity"]
        if type(price) is not int or type(quantity) is not int or min(price, quantity) < 0:
            raise ValueError("invalid line")
        gross += price * quantity
    if gross == 0:
        fee = 0
    else:
        fee = max(MINIMUM_FEE, (gross * RATE_BP + 9999) // 10000)
        if order.get("priority", False):
            fee += PRIORITY_FEE
        if order.get("loyalty", False) and gross >= LOYALTY_THRESHOLD:
            fee = max(0, fee - LOYALTY_REBATE)
    return {"gross_cents": gross, "fee_cents": fee, "net_cents": max(0, gross - fee)}
