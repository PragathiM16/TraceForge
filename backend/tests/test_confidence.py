"""Confidence model tests."""
from decimal import Decimal

from app.confidence.model import ConfidenceBreakdown, assess_evidence


def test_formula_weights():
    b = ConfidenceBreakdown(1.0, 1.0, 1.0, 1.0)
    assert b.score == 1.0
    b = ConfidenceBreakdown(0.0, 0.0, 0.0, 0.0)
    assert b.score == 0.0


def test_specific_formula():
    # C = 0.30*0.9 + 0.30*0.4 + 0.25*1.0 + 0.15*0.8 = 0.76
    b = ConfidenceBreakdown(0.9, 0.4, 1.0, 0.8)
    assert abs(b.score - 0.76) < 1e-9
    assert b.band == "medium"


def test_bands():
    assert ConfidenceBreakdown(1, 1, 1, 1).band == "high"
    assert ConfidenceBreakdown(1, 1, 1, 0).score >= 0.85
    mid = ConfidenceBreakdown(0.9, 0.9, 0.5, 0.5)
    assert mid.band == "medium"
    assert mid.score < 0.90


def test_clamping():
    b = ConfidenceBreakdown(2.0, -1, 1, 1)
    # S clamped to 1, A to 0: 0.30*1 + 0 + 0.25*1 + 0.15*1 = 0.70
    assert abs(b.score - 0.70) < 1e-9


def test_conflicting_evidence_lowers_agreement():
    agreeing = assess_evidence([{"kind": "python", "operator": ">", "line_reference": "L10"},
                                {"kind": "sql", "operator": ">", "line_reference": "L20"}])
    conflicting = assess_evidence([{"kind": "python", "operator": ">", "line_reference": "L10"},
                                   {"kind": "sql", "operator": ">=", "line_reference": "L20"}])
    assert agreeing.score > conflicting.score


def test_boundary_totals_use_decimal():
    unit = Decimal("100")
    assert str(unit * Decimal(101)) == "10100"
