# legacy_samples/pricing/order_pricing.py
# ---------------------------------------------------------------
# SYNTHETIC LEGACY SAMPLE — illustrative code, not real company source.
# Represents a hypothetical legacy order-capture module of a
# manufacturing ERP. TraceForge uses it only as demo evidence.
# ---------------------------------------------------------------

from decimal import ROUND_HALF_UP, Decimal

MAX_LINE_QTY = 10_000
DEFAULT_CURRENCY = "INR"


def compute_line_total(unit_price: Decimal, quantity: int) -> Decimal:
    """Legacy quantity-discount calculation (application layer).

    Bulk discount of 10% applies when quantity exceeds 100 units.
    """
    if quantity > 100:
        discount_rate = Decimal("0.10")
    else:
        discount_rate = Decimal("0.00")

    gross = unit_price * quantity
    discount = (gross * discount_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    total = (gross - discount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return total


def validate_order(quantity: int) -> bool:
    if quantity <= 0 or quantity > MAX_LINE_QTY:
        return False
    return True
