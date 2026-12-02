"""Confidence model.

C = 0.30*S + 0.30*A + 0.25*V + 0.15*K

S = source reliability, A = agreement between independent evidence sources,
V = deterministic extraction verification, K = context completeness.
All inputs are normalized to [0, 1].

This is a heuristic engineering confidence index, not a statistically
calibrated probability. High confidence never replaces human approval for
critical rules, and an unresolved critical conflict blocks transformation
regardless of the score.
"""
from __future__ import annotations

from dataclasses import dataclass

WEIGHTS = {"S": 0.30, "A": 0.30, "V": 0.25, "K": 0.15}


def clamp01(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


@dataclass
class ConfidenceBreakdown:
    source_reliability: float
    agreement: float
    verification: float
    context_completeness: float

    @property
    def score(self) -> float:
        c = (
            WEIGHTS["S"] * clamp01(self.source_reliability)
            + WEIGHTS["A"] * clamp01(self.agreement)
            + WEIGHTS["V"] * clamp01(self.verification)
            + WEIGHTS["K"] * clamp01(self.context_completeness)
        )
        return round(c, 4)

    @property
    def band(self) -> str:
        if self.score >= 0.90:
            return "high"
        if self.score >= 0.70:
            return "medium"
        return "low"

    def factors(self) -> dict:
        return {
            "S_source_reliability": round(clamp01(self.source_reliability), 4),
            "A_agreement": round(clamp01(self.agreement), 4),
            "V_verification": round(clamp01(self.verification), 4),
            "K_context_completeness": round(clamp01(self.context_completeness), 4),
            "score": self.score,
            "band": self.band,
            "formula": "C = 0.30S + 0.30A + 0.25V + 0.15K",
        }


def assess_evidence(evidence: list[dict]) -> ConfidenceBreakdown:
    """Derive factor scores from a set of normalized evidence records."""
    if not evidence:
        return ConfidenceBreakdown(0, 0, 0, 0)

    # S: source reliability — code + SQL files score higher than config notes.
    kinds = [e.get("kind") for e in evidence]
    s = 0.5
    if "python" in kinds and "sql" in kinds:
        s = 0.9
    elif "python" in kinds or "sql" in kinds:
        s = 0.8

    # A: agreement — do independent sources state the same threshold operator?
    operators = {e.get("operator") for e in evidence if e.get("operator")}
    if len(operators) <= 1 and operators:
        a = 0.95
    elif len(operators) == 2:
        a = 0.40  # conflicting sources: agreement is partial (both 10% discount)
    else:
        a = 0.5

    # V: deterministic extraction verification — line-referenced, re-parsable.
    v = 1.0 if all(e.get("line_reference") for e in evidence) else 0.6

    # K: context completeness — do we have config + surrounding logic?
    k = 0.4
    if "python" in kinds:
        k += 0.25
    if "sql" in kinds:
        k += 0.2
    if "config" in kinds:
        k += 0.15
    k = clamp01(k)

    return ConfidenceBreakdown(s, a, v, k)
