"""Modern pricing service (reference implementation of the vertical slice).

This is the hand-finished reference of the code the Transformation Agent
generates per the approved specification (SPEC-001). It exists in the
repository for review; the orchestrator generates an equivalent, versioned
copy per change artifact in `backend/generated_changes/CHG-xxx/`.

Approved rule: 10% discount when quantity > 100 (decision: approve_gt).
All money arithmetic uses `decimal.Decimal`.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

TWO_PLACES = Decimal("0.01")
DISCOUNT_RATE = Decimal("0.10")
BULK_THRESHOLD = 100


def compute_line_total(unit_price: Decimal, quantity: int) -> Decimal:
    """Gross - discount, rounded half-up to two decimal places."""
    if not isinstance(unit_price, Decimal):
        raise TypeError("unit_price must be Decimal")
    if quantity < 0:
        raise ValueError("quantity must be non-negative")

    gross = unit_price * quantity
    if quantity > BULK_THRESHOLD:
        discount = (gross * DISCOUNT_RATE).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    else:
        discount = Decimal("0.00")
    return (gross - discount).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def quote(unit_price: str, quantity: int) -> dict:
    """API-shaped quote used by the REST contract demonstration."""
    unit = Decimal(unit_price)
    gross = (unit * quantity).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    total = compute_line_total(unit, quantity)
    return {
        "gross_amount": str(gross),
        "discount_rate": str(DISCOUNT_RATE if quantity > BULK_THRESHOLD else Decimal("0.00")),
        "discount_amount": str(gross - total),
        "final_amount": str(total),
    }
