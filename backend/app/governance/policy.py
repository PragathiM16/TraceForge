"""Deterministic policy engine.

Independent of every agent. Encodes the release-gate rules:

- Unresolved critical conflict  -> transformation blocked.
- Missing business approval      -> transformation blocked.
- Failed critical parity test   -> release blocked.
- Missing traceability links    -> release blocked.
- Missing governance checks     -> release blocked.
- Agents cannot approve their own artifacts (approvals are only creatable
  via the human approval API, which requires an approver label and a
  rationale; agent records are structurally excluded).
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class PolicyDecision:
    allowed: bool
    reasons: list[str] = field(default_factory=list)


def transformation_allowed(
    rules: list[dict],
    conflicts: list[dict],
    approvals: list[dict],
) -> PolicyDecision:
    reasons: list[str] = []

    for c in conflicts:
        if c.get("status") == "unresolved" and c.get("critical", True):
            reasons.append(
                f"Unresolved critical conflict: {c.get('description', '')[:160]}"
            )

    critical = [r for r in rules if r.get("criticality") == "critical"]
    approved_rule_ids = {
        a.get("subject_id")
        for a in approvals
        if a.get("decision") in ("approve_gt", "approve_gte", "approve")
    }
    # At least one critical rule must be approved; superseded variants
    # (rejected during human conflict resolution) do not block.
    approved = [r for r in critical if r.get("rule_id") in approved_rule_ids]
    if critical and not approved:
        reasons.append(
            "No critical business rule has accountable human approval."
        )
    for r in critical:
        if r.get("status") == "candidate":
            reasons.append(
                f"Critical rule {r.get('rule_id')} is still a candidate awaiting approval."
            )
        if r.get("status") == "conflicted":
            reasons.append(
                f"Critical rule {r.get('rule_id')} is in 'conflicted' state."
            )

    return PolicyDecision(not reasons, reasons)


def release_allowed(
    transformation: PolicyDecision,
    test_status: str | None,
    traceability_complete: bool,
    governance_evaluated: bool,
    human_release_approval: bool,
) -> PolicyDecision:
    reasons: list[str] = []
    if not transformation.allowed:
        reasons.append("Transformation gate has not been satisfied.")
    if test_status != "passed":
        reasons.append(
            "Critical parity/functional tests have not passed "
            f"(status: {test_status or 'not run'})."
        )
    if not traceability_complete:
        reasons.append("Traceability chain incomplete for critical rules.")
    if not governance_evaluated:
        reasons.append("Governance checks have not been evaluated.")
    if not human_release_approval:
        reasons.append("Authorized human release approval is missing.")
    return PolicyDecision(not reasons, reasons)
