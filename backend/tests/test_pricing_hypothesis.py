"""Property-based parity tests (Hypothesis) for the modern pricing service."""
import pathlib
import sys
from decimal import ROUND_HALF_UP, Decimal

from hypothesis import given, settings as hsettings
from hypothesis import strategies as st

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from modernized_application.pricing_service import pricing  # noqa: E402


def legacy_reference(unit: Decimal, qty: int) -> Decimal:
    """Approved interpretation: 10% discount when quantity > 100."""
    gross = unit * qty
    discount = (
        (gross * Decimal("0.10")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if qty > 100
        else Decimal("0.00")
    )
    return (gross - discount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@hsettings(max_examples=200, deadline=None)
@given(
    unit_cents=st.integers(min_value=1, max_value=10_000),
    qty=st.integers(min_value=0, max_value=5_000),
)
def test_modern_matches_legacy_reference(unit_cents, qty):
    unit = Decimal(unit_cents) / Decimal(100)
    assert pricing.compute_line_total(unit, qty) == legacy_reference(unit, qty)


def test_boundary_table():
    expected = {50: "5000.00", 99: "9900.00", 100: "10000.00", 101: "9090.00", 150: "13500.00"}
    for qty, exp in expected.items():
        assert str(pricing.compute_line_total(Decimal("100"), qty)) == exp


def test_quote_shape():
    q = pricing.quote("100", 101)
    assert q["final_amount"] == "9090.00"
    assert q["discount_amount"] == "1010.00"
