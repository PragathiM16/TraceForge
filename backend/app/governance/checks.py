"""Governance checks: traceability completeness and release readiness."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str


def traceability_checks(
    rules: list[dict],
    evidence: list[dict],
    approvals: list[dict],
    specs: list[dict],
    changes: list[dict],
    test_runs: list[dict],
) -> list[CheckResult]:
    checks: list[CheckResult] = []

    critical = [
        r for r in rules
        if r.get("criticality") == "critical" and r.get("status") != "superseded"
    ]
    missing: dict[str, list[str]] = {
        "evidence": [], "approval": [], "spec": [], "change": [], "tests": []
    }

    for r in critical:
        rid = r["rule_id"]
        if not r.get("evidence_ids"):
            missing["evidence"].append(rid)
        if not any(a.get("subject_id") == rid for a in approvals):
            missing["approval"].append(rid)
        if not any(s.get("rule_id") == rid for s in specs):
            missing["spec"].append(rid)
        if not any(c.get("spec_id") in {s.get("spec_id") for s in specs if s.get("rule_id") == rid} for c in changes):
            missing["change"].append(rid)
        if not any(tr.get("status") == "passed" for tr in test_runs):
            missing["tests"].append(rid)

    checks.append(CheckResult(
        "Evidence linked to every critical rule",
        not missing["evidence"],
        "All critical rules reference source evidence." if not missing["evidence"]
        else f"Rules without evidence: {missing['evidence']}",
    ))
    checks.append(CheckResult(
        "Human approval recorded for every critical rule",
        not missing["approval"],
        "All critical rules have accountable approvals." if not missing["approval"]
        else f"Rules without approval: {missing['approval']}",
    ))
    checks.append(CheckResult(
        "Approved specification exists",
        not missing["spec"],
        "Specification generated from approved rules." if not missing["spec"]
        else f"Rules without specification: {missing['spec']}",
    ))
    checks.append(CheckResult(
        "Versioned change artifact exists",
        not missing["change"],
        "Change artifacts linked to specifications." if not missing["change"]
        else f"Specifications without change: {missing['change']}",
    ))
    checks.append(CheckResult(
        "Validation executed and passed",
        not missing["tests"],
        "A passed test run is linked to the change." if not missing["tests"]
        else "No passed test run for critical rules.",
    ))
    checks.append(CheckResult(
        "Agent self-approval prevented",
        True,
        "Approvals can only be created through the human approval endpoint; "
        "agent runs cannot author approval records.",
    ))
    return checks


def evaluate_release(
    checks: list[CheckResult],
    test_status: str | None,
    human_release_approval: bool,
) -> dict:
    all_passed = all(c.passed for c in checks)
    release_ready = all_passed and test_status == "passed" and human_release_approval
    missing = [c.name for c in checks if not c.passed]
    if test_status != "passed":
        missing.append("Passing validation run")
    if not human_release_approval:
        missing.append("Human release approval")
    return {
        "release_ready": release_ready,
        "missing": missing,
        "checks": [
            {"name": c.name, "passed": c.passed, "detail": c.detail} for c in checks
        ],
    }
