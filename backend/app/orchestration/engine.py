"""Central orchestrator: coordinates the six agents as real state transitions.

Every stage execution creates an AgentRun record, updates the workflow's
stage, and consults the deterministic policy engine before advancing.
"""
from __future__ import annotations

import datetime as dt
import pathlib
import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents import llm_adapter
from app.confidence.model import clamp01
from app.core.config import settings
from app.core.logging import new_workflow_id
from app import models
from app.discovery import analyzer
from app.governance import checks as gov_checks
from app.governance import policy
from app.knowledge import extractor
from app.transformation import generator
from app.validation import parity

LEGACY_SAMPLES_DIR = (
    pathlib.Path(__file__).resolve().parents[3] / "legacy_samples" / "pricing"
)

STAGES = [
    "CREATED",
    "INGESTED",
    "DISCOVERED",
    "RULES_EXTRACTED",
    "AWAITING_APPROVAL",
    "APPROVED",
    "ARCHITECTED",
    "TRANSFORMED",
    "VALIDATED",
    "GOVERNED",
    "RELEASE_READY",
]


def _now():
    return dt.datetime.now(dt.timezone.utc)


def _audit(db: Session, workflow_id: str, actor: str, action: str, detail: dict) -> None:
    db.add(models.AuditEvent(workflow_id=workflow_id, actor=actor, action=action, detail=detail))


def _next_id(db: Session, model, prefix: str, column: str) -> str:
    rows = db.execute(select(getattr(model, column))).scalars().all()
    used = {r for r in rows if r and r.startswith(prefix)}
    n = 1
    while f"{prefix}-{n:03d}" in used:
        n += 1
    return f"{prefix}-{n:03d}"


def _start_agent_run(db: Session, workflow_id: str, agent: str, input_ref: str) -> models.AgentRun:
    run = models.AgentRun(workflow_id=workflow_id, agent=agent, status="running", input_ref=input_ref)
    db.add(run)
    db.flush()
    return run


def _finish_agent_run(db: Session, run: models.AgentRun, output_ref: str, error: str = "") -> None:
    run.status = "failed" if error else "succeeded"
    run.finished_at = _now()
    run.output_ref = output_ref
    run.error = error


# ---------------------------------------------------------------- workflows


def create_workflow(db: Session, name: str = "Pricing modernization (demo)") -> models.Workflow:
    wf = models.Workflow(workflow_id=new_workflow_id(), name=name)
    db.add(wf)
    db.flush()
    _audit(db, wf.workflow_id, "system", "workflow.created", {"name": name})
    db.commit()
    return wf


def ingest_demo_files(db: Session, workflow: models.Workflow) -> models.Workflow:
    run = _start_agent_run(db, workflow.workflow_id, "discovery", "ingest:legacy_samples/pricing")
    files: list[analyzer.SourceFileDraft] = []
    for p in sorted(LEGACY_SAMPLES_DIR.glob("*")):
        if p.suffix not in (".py", ".sql", ".ini", ".cfg"):
            continue
        files.append(
            analyzer.SourceFileDraft(
                path=f"legacy_samples/pricing/{p.name}",
                language=analyzer.detect_language(p.name, ""),
                content=p.read_text(encoding="utf-8"),
                origin="demo",
            )
        )
    for f in files:
        db.add(
            models.SourceFile(
                workflow_id=workflow.workflow_id,
                path=f.path,
                language=f.language,
                content=f.content,
                size_bytes=len(f.content.encode("utf-8")),
                origin=f.origin,
                checksum=analyzer.checksum(f.content),
            )
        )
    workflow.stage = "INGESTED"
    workflow.updated_at = _now()
    _finish_agent_run(db, run, f"ingested:{len(files)}:files")
    _audit(db, workflow.workflow_id, "discovery-agent", "source.ingested", {"files": [f.path for f in files]})
    db.commit()
    return workflow


# ---------------------------------------------------------------- stage runs


def run_discovery(db: Session, workflow: models.Workflow) -> dict:
    run = _start_agent_run(db, workflow.workflow_id, "discovery", "source_files")
    src = db.execute(
        select(models.SourceFile).where(models.SourceFile.workflow_id == workflow.workflow_id)
    ).scalars().all()
    if not src:
        _finish_agent_run(db, run, "", "no source files ingested")
        workflow.status = "blocked"
        workflow.blocked_reason = "No source files to discover."
        db.commit()
        return {"error": "no_source_files"}

    drafts = [
        analyzer.SourceFileDraft(path=s.path, language=s.language, content=s.content, origin=s.origin)
        for s in src
    ]
    existing = db.execute(select(models.Evidence)).scalars().all()
    counter_start = max(
        (int(e.evidence_id.split("-")[1]) for e in existing if e.evidence_id.startswith("EVD-")),
        default=0,
    )
    result = analyzer.run_discovery(drafts, evidence_prefix="EVD", counter_start=counter_start)

    for ev in result.evidence:
        db.add(
            models.Evidence(
                evidence_id=ev.evidence_id,
                workflow_id=workflow.workflow_id,
                file_path=ev.file_path,
                start_line=ev.start_line,
                end_line=ev.end_line,
                kind=ev.kind,
                description=ev.description,
                excerpt=ev.excerpt,
            )
        )
    workflow.stage = "DISCOVERED"
    workflow.updated_at = _now()
    _finish_agent_run(db, run, f"evidence:{len(result.evidence)}")
    _audit(
        db, workflow.workflow_id, "discovery-agent", "discovery.completed",
        {"files": len(result.inventory), "evidence": len(result.evidence), "unsupported": result.unsupported},
    )
    db.commit()
    return {
        "inventory": result.inventory,
        "dependencies": result.dependencies,
        "evidence_count": len(result.evidence),
        "unsupported": result.unsupported,
    }


def run_knowledge(db: Session, workflow: models.Workflow) -> dict:
    run = _start_agent_run(db, workflow.workflow_id, "knowledge", "evidence:EVD-*")
    evidence = db.execute(
        select(models.Evidence).where(models.Evidence.workflow_id == workflow.workflow_id)
    ).scalars().all()
    if not evidence:
        _finish_agent_run(db, run, "", "no evidence")
        workflow.status = "blocked"
        workflow.blocked_reason = "Discovery has not produced evidence."
        db.commit()
        return {"error": "no_evidence"}

    ev_dicts = [
        {
            "evidence_id": e.evidence_id,
            "kind": e.kind,
            "description": e.description,
            "excerpt": e.excerpt,
            "file_path": e.file_path,
            "start_line": e.start_line,
        }
        for e in evidence
    ]
    rules = extractor.extract_rules(ev_dicts)
    conflict = extractor.detect_conflict(rules)

    rule_summaries = []
    from app.confidence.model import assess_evidence

    for r in rules:
        rule_id = _next_id(db, models.BusinessRule, "RULE", "rule_id")
        breakdown = assess_evidence(r.evidence)
        status = "conflicted" if conflict else "candidate"
        db.add(
            models.BusinessRule(
                rule_id=rule_id,
                workflow_id=workflow.workflow_id,
                name=r.name,
                category=r.category,
                criticality=r.criticality,
                operator=r.operator,
                threshold=r.threshold,
                discount_rate=r.discount_rate,
                evidence_ids=[e["evidence_id"] for e in r.evidence],
                confidence=breakdown.score,
                confidence_factors=breakdown.factors(),
                confidence_band=breakdown.band,
                status=status,
                impact=r.description,
            )
        )
        db.flush()  # make the new ID visible to the next _next_id query
        rule_summaries.append(
            {
                "rule_id": rule_id,
                "name": r.name,
                "operator": r.operator,
                "threshold": r.threshold,
                "evidence_ids": [e["evidence_id"] for e in r.evidence],
                "confidence": breakdown.score,
                "band": breakdown.band,
                "status": status,
            }
        )

    if conflict:
        conflict.rule_ids = [rs["rule_id"] for rs in rule_summaries[:2]]
        db.add(
            models.Conflict(
                workflow_id=workflow.workflow_id,
                description=conflict.description,
                evidence_ids=conflict.evidence_ids,
                rule_ids=conflict.rule_ids,
                divergence_point=conflict.divergence_point,
                financial_impact=conflict.financial_impact,
                status="unresolved",
            )
        )
        workflow.stage = "AWAITING_APPROVAL"
        workflow.status = "blocked"
        workflow.blocked_reason = (
            "Unresolved critical business-rule conflict: transformation is blocked "
            "until a human resolves the pricing threshold conflict."
        )
    else:
        workflow.stage = "RULES_EXTRACTED"
        workflow.status = "in_progress"
        workflow.blocked_reason = ""

    _finish_agent_run(db, run, f"rules:{len(rule_summaries)}:conflict:{bool(conflict)}")
    _audit(
        db, workflow.workflow_id, "knowledge-agent", "rules.extracted",
        {"rules": len(rule_summaries), "conflict_detected": bool(conflict)},
    )
    db.commit()
    return {"rules": rule_summaries, "conflict_detected": bool(conflict)}


def approve_conflict(
    db: Session,
    workflow: models.Workflow,
    decision: str,
    rationale: str,
    approver: str,
) -> dict:
    """Human-only approval. decision: 'gt' or 'gte'."""
    if decision not in ("gt", "gte"):
        raise ValueError("decision must be 'gt' (strictly greater) or 'gte' (greater or equal)")
    if not rationale.strip() or not approver.strip():
        raise ValueError("rationale and approver label are required for accountable approval")

    rules = (
        db.execute(
            select(models.BusinessRule).where(models.BusinessRule.workflow_id == workflow.workflow_id)
        )
        .scalars()
        .all()
    )
    conflicts = (
        db.execute(
            select(models.Conflict).where(models.Conflict.workflow_id == workflow.workflow_id)
        )
        .scalars()
        .all()
    )
    approval_id = _next_id(db, models.Approval, "APR", "approval_id")
    subject_rule = rules[0] if rules else None
    chosen_rule = next(
        (r for r in rules if (r.operator == ">" if decision == "gt" else r.operator == ">=")),
        subject_rule,
    )

    ev_ids = chosen_rule.evidence_ids if chosen_rule else []
    db.add(
        models.Approval(
            approval_id=approval_id,
            workflow_id=workflow.workflow_id,
            subject_type="business_rule",
            subject_id=chosen_rule.rule_id if chosen_rule else "",
            decision=f"approve_{decision}",
            rationale=rationale,
            approver=approver,
            evidence_ids=ev_ids,
        )
    )

    for c in conflicts:
        if c.status == "unresolved":
            c.status = "resolved"
            c.resolution_approval = approval_id
            c.resolved_at = _now()
    # Chosen rule becomes approved; the rejected variant is superseded
    # (record preserved — never overwritten or deleted).
    for r in rules:
        if r.status == "conflicted":
            if chosen_rule and r.rule_id == chosen_rule.rule_id:
                r.status = "approved"
            else:
                r.status = "superseded"
    workflow.stage = "APPROVED"
    workflow.status = "in_progress"
    workflow.blocked_reason = ""
    _audit(
        db, workflow.workflow_id, approver, "conflict.resolved.human_approval",
        {
            "approval_id": approval_id,
            "decision": decision,
            "rule_id": chosen_rule.rule_id if chosen_rule else "",
            "conflicts_resolved": len(conflicts),
        },
    )

    # Generate the approved specification.
    spec_id = _next_id(db, models.Specification, "SPEC", "spec_id")
    op = ">" if decision == "gt" else ">="
    thr = chosen_rule.threshold if chosen_rule else 100
    rate = chosen_rule.discount_rate if chosen_rule else 0.10
    spec_body = {
        "name": "Order pricing — quantity bulk discount",
        "inputs": ["unit_price: Decimal", "quantity: int"],
        "gross_amount": "unit_price * quantity",
        "discount": {
            "rate": rate,
            "condition": f"quantity {op} {thr}",
        },
        "final_amount": "gross_amount - discount",
        "rounding": "two decimal places (Decimal, ROUND_HALF_UP)",
        "approved_interpretation": op,
        "boundary_expectations": [
            {"quantity": 50, "discount": 0.0, "final": "5000.00"},
            {"quantity": 99, "discount": 0.0, "final": "9900.00"},
            {"quantity": 100, "discount": 0.0, "final": "10000.00"},
            {"quantity": 101, "discount": 0.10, "final": "9090.00"},
            {"quantity": 150, "discount": 0.10, "final": "13500.00"},
        ],
        "example": {"unit_price": "100", "quantity": 101, "gross": "10100", "discount": "1010", "final": "9090"},
        "source_rule": chosen_rule.rule_id if chosen_rule else "",
        "approval": approval_id,
    }
    db.add(
        models.Specification(
            spec_id=spec_id,
            workflow_id=workflow.workflow_id,
            rule_id=chosen_rule.rule_id if chosen_rule else "",
            approval_id=approval_id,
            body=spec_body,
        )
    )
    _audit(
        db, workflow.workflow_id, "system", "specification.generated",
        {"spec_id": spec_id, "from_approval": approval_id},
    )
    db.commit()
    return {
        "approval_id": approval_id,
        "spec_id": spec_id,
        "decision": decision,
        "approved_rule": chosen_rule.rule_id if chosen_rule else "",
    }


def run_architecture(db: Session, workflow: models.Workflow) -> dict:
    run = _start_agent_run(db, workflow.workflow_id, "architecture", "spec:*")
    spec = db.execute(
        select(models.Specification).where(models.Specification.workflow_id == workflow.workflow_id)
    ).scalars().first()
    if not spec:
        _finish_agent_run(db, run, "", "no approved specification")
        workflow.status = "blocked"
        workflow.blocked_reason = "No approved specification: architecture cannot proceed."
        db.commit()
        return {"error": "no_spec"}

    comp_id = _next_id(db, models.Component, "COMP", "comp_id")
    detail = {
        "component": "pricing-service",
        "responsibility": "Compute order line totals with the approved quantity-discount rule",
        "api_contract": {
            "POST /api/v1/pricing/quote": {
                "request": {"unit_price": "string(Decimal)", "quantity": "int"},
                "response": {
                    "gross_amount": "string(Decimal)",
                    "discount_rate": "string(Decimal)",
                    "discount_amount": "string(Decimal)",
                    "final_amount": "string(Decimal)",
                },
                "errors": ["400 validation_error", "422 unprocessable_entity"],
                "version": "v1",
            }
        },
        "data_ownership": "Pricing owns discount configuration; order quantity supplied by the order module",
        "dependencies": ["order module (event-ready, versioned interface)", "shipment module boundary", "invoice module boundary", "status-tracking module boundary"],
        "other_boundaries": (
            "Order, shipment, invoice and status-tracking modules are architectural "
            "boundaries in this prototype, not fully implemented services. The working "
            "vertical slice is the pricing module."
        ),
        "integration": "Event-ready design; transactional-outbox pattern documented in docs/architecture.md",
        "migration": "Strangler Fig: route pricing calls through the API gateway, migrate quote traffic incrementally, keep legacy as fallback until parity is proven.",
    }
    db.add(
        models.Component(
            comp_id=comp_id,
            workflow_id=workflow.workflow_id,
            spec_id=spec.spec_id,
            name="Pricing Service (vertical slice)",
            boundary="Bounded context: pricing",
            detail=detail,
        )
    )
    workflow.stage = "ARCHITECTED"
    _finish_agent_run(db, run, comp_id)
    _audit(db, workflow.workflow_id, "architecture-agent", "architecture.proposed", {"comp_id": comp_id})
    db.commit()
    return {"comp_id": comp_id, "detail": detail}


def run_transformation(
    db: Session, workflow: models.Workflow, defect_mode: str = "none"
) -> dict:
    # Policy gate: transformation requires approved critical rules and no
    # unresolved critical conflicts.
    rules = db.execute(
        select(models.BusinessRule).where(models.BusinessRule.workflow_id == workflow.workflow_id)
    ).scalars().all()
    conflicts = db.execute(
        select(models.Conflict).where(models.Conflict.workflow_id == workflow.workflow_id)
    ).scalars().all()
    approvals = db.execute(
        select(models.Approval).where(models.Approval.workflow_id == workflow.workflow_id)
    ).scalars().all()
    decision = policy.transformation_allowed(
        [r.__dict__ for r in rules], [c.__dict__ for c in conflicts], [a.__dict__ for a in approvals]
    )
    if not decision.allowed:
        workflow.status = "blocked"
        workflow.blocked_reason = " | ".join(decision.reasons)
        _audit(db, workflow.workflow_id, "policy-engine", "transformation.blocked", {"reasons": decision.reasons})
        db.commit()
        return {"blocked": True, "reasons": decision.reasons}

    run = _start_agent_run(db, workflow.workflow_id, "transformation", f"spec;defect={defect_mode}")
    spec = db.execute(
        select(models.Specification).where(models.Specification.workflow_id == workflow.workflow_id)
    ).scalars().first()
    chosen_rule = next((r for r in rules if r.status == "approved"), rules[0] if rules else None)
    approval = next((a for a in approvals if a.decision.startswith("approve_")), None)
    if not spec or not chosen_rule or not approval:
        _finish_agent_run(db, run, "", "missing spec/rule/approval linkage")
        db.commit()
        return {"error": "missing_linkage"}

    change_id = _next_id(db, models.Change, "CHG", "change_id")
    gen = generator.generate_pricing_change(
        change_id=change_id,
        spec_id=spec.spec_id,
        rule_id=chosen_rule.rule_id,
        approval_id=approval.approval_id,
        operator=chosen_rule.operator or ">",
        threshold=chosen_rule.threshold or 100,
        discount_rate=chosen_rule.discount_rate or 0.10,
        generated_root=settings.GENERATED_ROOT,
        defect_mode=defect_mode,
    )
    db.add(
        models.Change(
            change_id=change_id,
            workflow_id=workflow.workflow_id,
            spec_id=spec.spec_id,
            branch=gen.branch,
            code=gen.code,
            summary=gen.summary,
            status="proposed",
            review_status="pending_human_review",
            defect_mode=defect_mode,
        )
    )
    workflow.stage = "TRANSFORMED"
    _finish_agent_run(db, run, change_id)
    _audit(
        db, workflow.workflow_id, "transformation-agent", "change.generated",
        {"change_id": change_id, "defect_mode": defect_mode, "branch": gen.branch},
    )
    db.commit()
    return {"change_id": change_id, "branch": gen.branch, "defect_mode": defect_mode, "summary": gen.summary}


def run_validation(db: Session, workflow: models.Workflow) -> dict:
    run = _start_agent_run(db, workflow.workflow_id, "validation", "change:CHG-*")
    change = (
        db.execute(
            select(models.Change)
            .where(models.Change.workflow_id == workflow.workflow_id)
            .order_by(models.Change.id.desc())
        )
        .scalars()
        .first()
    )
    if not change:
        _finish_agent_run(db, run, "", "no change artifact")
        db.commit()
        return {"error": "no_change"}

    rules = db.execute(
        select(models.BusinessRule).where(models.BusinessRule.workflow_id == workflow.workflow_id)
    ).scalars().all()
    chosen_rule = next((r for r in rules if r.status == "approved"), rules[0])
    op = chosen_rule.operator if chosen_rule and chosen_rule.status == "approved" else ">"

    module_path = (
        pathlib.Path(settings.GENERATED_ROOT) / change.change_id / "pricing_service.py"
    )
    if not module_path.exists():
        _finish_agent_run(db, run, "", "generated module missing on disk")
        db.commit()
        return {"error": "generated_module_missing"}

    report = parity.run_parity(
        str(module_path), op, chosen_rule.threshold or 100, chosen_rule.discount_rate or 0.10
    )
    run_id = _next_id(db, models.TestRun, "RES", "run_id")
    db.add(
        models.TestRun(
            run_id=run_id,
            workflow_id=workflow.workflow_id,
            change_id=change.change_id,
            passed=report.passed,
            failed=report.failed,
            status=report.status,
            cases=[c.__dict__ for c in report.cases],
            report=report.to_dict(),
        )
    )
    if report.status == "failed":
        defect_id = _next_id(db, models.Defect, "DEF", "defect_id")
        failed = [c for c in report.cases if not c.passed]
        db.add(
            models.Defect(
                defect_id=defect_id,
                workflow_id=workflow.workflow_id,
                change_id=change.change_id,
                test_case=failed[0].case_id if failed else "",
                severity="critical",
                description=(
                    f"Parity failure: {len(failed)} case(s) mismatch between legacy "
                    f"reference and modern implementation. First failure: "
                    f"{failed[0].detail if failed else ''}"
                ),
                status="open",
            )
        )
        workflow.status = "blocked"
        workflow.blocked_reason = "Failed critical parity tests: release blocked."
        workflow.stage = "VALIDATED"
    else:
        workflow.stage = "VALIDATED"
        workflow.status = "in_progress"
        workflow.blocked_reason = ""

    _finish_agent_run(db, run, f"{run_id}:{report.status}")
    _audit(
        db, workflow.workflow_id, "validation-agent", "validation.completed",
        {"run_id": run_id, "status": report.status, "passed": report.passed, "failed": report.failed},
    )
    db.commit()
    return report.to_dict() | {"run_id": run_id}


def run_governance(db: Session, workflow: models.Workflow) -> dict:
    run = _start_agent_run(db, workflow.workflow_id, "governance", "workflow:*")
    rules = db.execute(
        select(models.BusinessRule).where(models.BusinessRule.workflow_id == workflow.workflow_id)
    ).scalars().all()
    evidence = db.execute(
        select(models.Evidence).where(models.Evidence.workflow_id == workflow.workflow_id)
    ).scalars().all()
    approvals = db.execute(
        select(models.Approval).where(models.Approval.workflow_id == workflow.workflow_id)
    ).scalars().all()
    specs = db.execute(
        select(models.Specification).where(models.Specification.workflow_id == workflow.workflow_id)
    ).scalars().all()
    changes = db.execute(
        select(models.Change).where(models.Change.workflow_id == workflow.workflow_id)
    ).scalars().all()
    test_runs = db.execute(
        select(models.TestRun).where(models.TestRun.workflow_id == workflow.workflow_id)
    ).scalars().all()

    trace_checks = gov_checks.traceability_checks(
        [r.__dict__ for r in rules],
        [e.__dict__ for e in evidence],
        [a.__dict__ for a in approvals],
        [s.__dict__ for s in specs],
        [c.__dict__ for c in changes],
        [t.__dict__ for t in test_runs],
    )
    latest_test_status = test_runs[-1].status if test_runs else None

    # Human release approval is a separate recorded human action; the
    # governance agent cannot supply it.
    release_approved = any(
        a.action == "release.approved.human" for a in db.execute(select(models.AuditEvent)).scalars().all()
        if a.workflow_id == workflow.workflow_id
    )

    result = gov_checks.evaluate_release(trace_checks, latest_test_status, release_approved)
    gov_id = _next_id(db, models.GovernanceRecord, "GOV", "gov_id")
    db.add(
        models.GovernanceRecord(
            gov_id=gov_id,
            workflow_id=workflow.workflow_id,
            checks=result["checks"],
            release_ready=result["release_ready"],
            missing=result["missing"],
        )
    )
    workflow.stage = "GOVERNED"
    if result["release_ready"]:
        workflow.status = "in_progress"
        workflow.blocked_reason = ""
    else:
        workflow.status = "blocked"
        workflow.blocked_reason = "Release blocked: " + "; ".join(result["missing"])
    _finish_agent_run(db, run, gov_id)
    _audit(
        db, workflow.workflow_id, "governance-agent", "governance.evaluated",
        {"gov_id": gov_id, "release_ready": result["release_ready"], "missing": result["missing"]},
    )
    db.commit()
    return result | {"gov_id": gov_id}


def approve_release(db: Session, workflow: models.Workflow, approver: str, rationale: str) -> dict:
    """Human release approval. The approval is recorded first; release
    readiness is then (re)evaluated by the governance checks. A human can
    approve, but missing evidence or failing tests still block the release."""
    if not approver.strip() or not rationale.strip():
        raise ValueError("approver and rationale are required")

    test_runs = db.execute(
        select(models.TestRun).where(models.TestRun.workflow_id == workflow.workflow_id)
    ).scalars().all()
    if not test_runs:
        _audit(db, workflow.workflow_id, "policy-engine", "release.approval.rejected",
               {"reasons": ["no validation run exists"]})
        db.commit()
        return {"approved": False, "reasons": ["no validation run exists"]}
    if test_runs[-1].status != "passed":
        reasons = ["critical parity tests have not passed; release blocked"]
        _audit(db, workflow.workflow_id, "policy-engine", "release.approval.rejected",
               {"reasons": reasons})
        db.commit()
        return {"approved": False, "reasons": reasons}

    # Record the human release approval, then let governance re-evaluate.
    _audit(db, workflow.workflow_id, approver, "release.approved.human",
           {"rationale": rationale})

    result = run_governance(db, workflow)
    if result["release_ready"]:
        workflow.stage = "RELEASE_READY"
        workflow.status = "completed"
        workflow.blocked_reason = ""
        db.commit()
        return {"approved": True, "gov_id": result["gov_id"]}
    db.commit()
    return {"approved": False, "reasons": result["missing"], "gov_id": result["gov_id"]}


def get_workflow(db: Session, workflow_id: str) -> models.Workflow | None:
    return db.execute(
        select(models.Workflow).where(models.Workflow.workflow_id == workflow_id)
    ).scalar_one_or_none()
