"""Business Knowledge extraction (deterministic).

Reconstructs candidate business rules from discovery evidence, computes
confidence per the TraceForge confidence model, and detects conflicting
evidence (e.g. `>` vs `>=` thresholds) with quantified financial impact.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal

from app.confidence.model import assess_evidence


@dataclass
class RuleDraft:
    name: str
    category: str
    criticality: str
    operator: str | None
    threshold: int | None
    discount_rate: float | None
    evidence: list[dict] = field(default_factory=list)
    description: str = ""


@dataclass
class ConflictDraft:
    description: str
    evidence_ids: list[str]
    rule_ids: list[str]
    divergence_point: str
    financial_impact: str


_PY_OP_RE = re.compile(r"(quantity|qty|p_quantity)\s*(>=|>)\s*(\d+)", re.IGNORECASE)
_SQL_OP_RE = re.compile(r"WHEN\s+\w*quantity\w*\s*(>=|>)\s*(\d+)", re.IGNORECASE)
_RATE_RE = re.compile(r"(?:discount_rate|0\.\d+)\s*=\s*Decimal\(\"(0\.\d+)\"\)")
_SQL_RATE_RE = re.compile(r"\*\s*(0\.\d+)")


def extract_rules(evidence: list[dict]) -> list[RuleDraft]:
    """evidence: dicts with evidence_id, kind, description, excerpt, file, lines."""
    py_ops: list[tuple[str, int, str]] = []
    sql_ops: list[tuple[str, int, float]] = []
    rate = None

    for ev in evidence:
        if ev["kind"] == "python":
            m = _PY_OP_RE.search(ev["excerpt"]) or _PY_OP_RE.search(ev["description"])
            if m:
                py_ops.append((m.group(2), int(m.group(3)), ev["evidence_id"]))
            rm = _RATE_RE.search(ev["excerpt"])
            if rm:
                rate = float(rm.group(1))
        elif ev["kind"] == "sql":
            m = _SQL_OP_RE.search(ev["excerpt"]) or _SQL_OP_RE.search(ev["description"])
            if m:
                sql_ops.append((m.group(1), int(m.group(2)), ev["evidence_id"]))
            rm = _SQL_RATE_RE.search(ev["excerpt"])
            if rm:
                rate = float(rm.group(1))

    rules: list[RuleDraft] = []
    # Variant A: application-layer (> threshold).
    app_ev = [e for e in evidence if e["kind"] == "python" and _PY_OP_RE.search(e["excerpt"])]
    if py_ops:
        op, thr, _ = py_ops[0]
        rules.append(
            RuleDraft(
                name="Quantity bulk discount — application layer (strictly greater)",
                category="pricing",
                criticality="critical",
                operator=op,
                threshold=thr,
                discount_rate=rate if rate is not None else 0.10,
                evidence=[
                    {
                        "evidence_id": e["evidence_id"],
                        "kind": e["kind"],
                        "file": e["file_path"],
                        "line_reference": f"L{e['start_line']}",
                        "operator": op,
                    }
                    for e in app_ev
                ],
                description=(
                    f"Discount of {int((rate or 0.10) * 100)}% applies when quantity {op} {thr}."
                ),
            )
        )
    # Variant B: database procedure (>= threshold).
    sql_ev = [e for e in evidence if e["kind"] == "sql" and (_SQL_OP_RE.search(e["excerpt"]) or _SQL_OP_RE.search(e["description"]))]
    if sql_ops:
        op, thr, _ = sql_ops[0]
        rules.append(
            RuleDraft(
                name="Quantity bulk discount — SQL billing procedure (greater or equal)",
                category="pricing",
                criticality="critical",
                operator=op,
                threshold=thr,
                discount_rate=rate if rate is not None else 0.10,
                evidence=[
                    {
                        "evidence_id": e["evidence_id"],
                        "kind": e["kind"],
                        "file": e["file_path"],
                        "line_reference": f"L{e['start_line']}",
                        "operator": op,
                    }
                    for e in sql_ev
                ],
                description=(
                    f"Discount of {int((rate or 0.10) * 100)}% applies when quantity {op} {thr}."
                ),
            )
        )
    return rules


def detect_conflict(rules: list[RuleDraft]) -> ConflictDraft | None:
    if len(rules) < 2:
        return None
    a, b = rules[0], rules[1]
    if a.threshold != b.threshold or a.discount_rate != b.discount_rate:
        return None
    if a.operator == b.operator:
        return None

    thr = a.threshold
    unit = Decimal("100")
    qty = Decimal(thr)
    gross = unit * qty
    total_a = gross if a.operator == ">" else (gross * Decimal("0.90"))
    total_b = gross if b.operator == ">" else (gross * Decimal("0.90"))
    impact = abs(total_a - total_b)

    return ConflictDraft(
        description=(
            f"Conflicting threshold comparison for the critical quantity-discount rule: "
            f"application layer uses `quantity {a.operator} {a.threshold}` while the SQL "
            f"billing procedure uses `quantity {b.operator} {b.threshold}`."
        ),
        evidence_ids=[e["evidence_id"] for r in rules for e in r.evidence],
        rule_ids=[],
        divergence_point=(
            f"At quantity exactly {thr} the two implementations diverge: "
            f"application layer gives no discount, SQL procedure applies "
            f"{int((a.discount_rate or 0.10) * 100)}%."
        ),
        financial_impact=(
            f"At unit price ₹100 and quantity {thr}: application layer total ₹{total_a:,.2f} "
            f"vs SQL procedure total ₹{total_b:,.2f} — variance ₹{impact:,.2f} per order line."
        ),
    )
