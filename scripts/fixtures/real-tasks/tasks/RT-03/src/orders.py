"""Order pricing helpers. Fix the bugs; keep the public signatures."""

DISCOUNTS = {"SAVE10": 0.10, "VIP20": 0.20}


def calculate_total(items, coupon=None, tax_rate=0.0):
    """Return the rounded total for `items` (list of (sku, qty, unit_price)).

    Rules:
    - qty must be a positive integer; unit_price must be non-negative. Otherwise raise ValueError.
    - The coupon discount (if any) applies to the subtotal before tax.
    - Coupon codes are case-insensitive; unknown codes are ignored.
    - Tax applies to the discounted subtotal; result is rounded to 2 decimals.
    """
    subtotal = 0.0
    for _sku, qty, unit_price in items:
        subtotal += qty * unit_price
    total = subtotal * (1.0 + tax_rate)
    if coupon is not None:
        rate = DISCOUNTS.get(coupon, 0.0)
        total -= subtotal * rate
    return total
