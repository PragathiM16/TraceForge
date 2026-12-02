"""TraceForge REST API (v1).

All responses are JSON with proper status codes. State-changing actions are
workflow-scoped; the only approval paths are the human approval endpoints.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app import models
from app.agents.registry import AGENTS
from app.core.config import settings
from app.database.session import get_db
from app.orchestration import engine
from app.schemas import (
    ApprovalRequest,
    ReleaseApprovalRequest,
    TransformationRequest,
)

router = APIRouter(prefix="/api/v1")


def _wf(db: Session, workflow_id: str) -> models.Workflow:
    wf = engine.get_workflow(db, workflow_id)
    if not wf:
        raise HTTPException(404, f"workflow {workflow_id} not found")
    return wf


def _latest_workflow(db: Session) -> models.Workflow:
    wf = db.execute(select(models.Workflow).order_by(models.Workflow.id.desc())).scalars().first()
    if not wf:
        raise HTTPException(404, "no workflow exists; initialize the demo first")
    return wf


# ------------------------------------------------------------------ health


@router.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(select(models.Workflow).limit(1))
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "llm_adapter": "enabled" if settings.llm_enabled else "local-deterministic",
    }


# ------------------------------------------------------------------ demo


@router.post("/demo/init")
def demo_init(db: Session = Depends(get_db)):
    """Load the built-in synthetic legacy sample and run discovery +
    rule extraction, stopping at the approval gate."""
    wf = engine.create_workflow(db)
    engine.ingest_demo_files(db, wf)
    discovery = engine.run_discovery(db, wf)
    knowledge = engine.run_knowledge(db, wf)
    return {
        "workflow_id": wf.workflow_id,
        "stage": wf.stage,
        "status": wf.status,
        "blocked_reason": wf.blocked_reason,
        "discovery": discovery,
        "knowledge": knowledge,
        "note": "Synthetic legacy sample loaded (illustrative, not real company source).",
    }


@router.post("/demo/reset")
def demo_reset(db: Session = Depends(get_db)):
    """Safely reset demo data. Source code and configuration are untouched;
    only database records and generated change artifacts are removed."""
    for table in (
        models.AuditEvent, models.GovernanceRecord, models.Defect, models.TestRun,
        models.Change, models.Component, models.Specification, models.Approval,
        models.Conflict, models.BusinessRule, models.Evidence, models.SourceFile,
        models.AgentRun, models.Workflow,
    ):
        db.execute(delete(table))
    db.commit()
    return {"reset": True}


# ------------------------------------------------------------------ workflows


@router.get("/workflows")
def list_workflows(db: Session = Depends(get_db)):
    wfs = db.execute(select(models.Workflow).order_by(models.Workflow.id.desc())).scalars().all()
    out = []
    for wf in wfs:
        runs = db.execute(
            select(models.AgentRun).where(models.AgentRun.workflow_id == wf.workflow_id)
        ).scalars().all()
        out.append(
            {
                "workflow_id": wf.workflow_id,
                "name": wf.name,
                "stage": wf.stage,
                "status": wf.status,
                "blocked_reason": wf.blocked_reason,
                "created_at": wf.created_at.isoformat(),
                "updated_at": wf.updated_at.isoformat(),
                "agent_runs": [
                    {
                        "agent": r.agent, "status": r.status,
                        "started_at": r.started_at.isoformat(),
                        "finished_at": r.finished_at.isoformat() if r.finished_at else None,
                        "input_ref": r.input_ref, "output_ref": r.output_ref, "error": r.error,
                    }
                    for r in runs
                ],
            }
        )
    return {"workflows": out, "total": len(out)}


@router.get("/workflows/{workflow_id}")
def get_workflow(workflow_id: str, db: Session = Depends(get_db)):
    wf = _wf(db, workflow_id)
    runs = db.execute(
        select(models.AgentRun).where(models.AgentRun.workflow_id == workflow_id)
    ).scalars().all()
    return {
        "workflow_id": wf.workflow_id,
        "name": wf.name,
        "stage": wf.stage,
        "status": wf.status,
        "blocked_reason": wf.blocked_reason,
        "created_at": wf.created_at.isoformat(),
        "updated_at": wf.updated_at.isoformat(),
        "error": wf.error,
        "agent_runs": [
            {
                "agent": r.agent, "status": r.status,
                "started_at": r.started_at.isoformat(),
                "finished_at": r.finished_at.isoformat() if r.finished_at else None,
                "input_ref": r.input_ref, "output_ref": r.output_ref, "error": r.error,
            }
            for r in runs
        ],
    }


# ------------------------------------------------------------------ stages


@router.post("/workflows/{workflow_id}/discovery")
def run_discovery(workflow_id: str, db: Session = Depends(get_db)):
    wf = _wf(db, workflow_id)
    return engine.run_discovery(db, wf)


@router.post("/workflows/{workflow_id}/knowledge")
def run_knowledge(workflow_id: str, db: Session = Depends(get_db)):
    wf = _wf(db, workflow_id)
    return engine.run_knowledge(db, wf)


@router.post("/workflows/{workflow_id}/architecture")
def run_architecture(workflow_id: str, db: Session = Depends(get_db)):
    wf = _wf(db, workflow_id)
    return engine.run_architecture(db, wf)


@router.post("/workflows/{workflow_id}/transformation")
def run_transformation(
    workflow_id: str,
    body: TransformationRequest | None = None,
    db: Session = Depends(get_db),
):
    wf = _wf(db, workflow_id)
    defect_mode = body.defect_mode if body else "none"
    result = engine.run_transformation(db, wf, defect_mode=defect_mode)
    if result.get("blocked"):
        raise HTTPException(409, {"blocked": True, "reasons": result["reasons"]})
    return result


@router.post("/workflows/{workflow_id}/validation")
def run_validation(workflow_id: str, db: Session = Depends(get_db)):
    wf = _wf(db, workflow_id)
    return engine.run_validation(db, wf)


@router.post("/workflows/{workflow_id}/governance")
def run_governance(workflow_id: str, db: Session = Depends(get_db)):
    wf = _wf(db, workflow_id)
    return engine.run_governance(db, wf)


# ------------------------------------------------------------------ approval


@router.post("/workflows/{workflow_id}/approvals")
def human_approval(
    workflow_id: str, body: ApprovalRequest, db: Session = Depends(get_db)
):
    """Human approval of the conflicting critical pricing rule."""
    wf = _wf(db, workflow_id)
    try:
        return engine.approve_conflict(db, wf, body.decision, body.rationale, body.approver)
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@router.post("/workflows/{workflow_id}/release-approval")
def human_release_approval(
    workflow_id: str, body: ReleaseApprovalRequest, db: Session = Depends(get_db)
):
    wf = _wf(db, workflow_id)
    try:
        result = engine.approve_release(db, wf, body.approver, body.rationale)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    if not result["approved"]:
        raise HTTPException(409, {"blocked": True, "reasons": result["reasons"]})
    return result


# ------------------------------------------------------------------ artifacts


@router.get("/workflows/{workflow_id}/evidence")
def list_evidence(workflow_id: str, db: Session = Depends(get_db)):
    _wf(db, workflow_id)
    rows = db.execute(
        select(models.Evidence).where(models.Evidence.workflow_id == workflow_id)
        .order_by(models.Evidence.evidence_id)
    ).scalars().all()
    return {"evidence": [
        {
            "evidence_id": e.evidence_id, "file_path": e.file_path,
            "start_line": e.start_line, "end_line": e.end_line, "kind": e.kind,
            "description": e.description, "excerpt": e.excerpt,
            "created_at": e.created_at.isoformat(),
        } for e in rows
    ]}


@router.get("/workflows/{workflow_id}/rules")
def list_rules(workflow_id: str, db: Session = Depends(get_db)):
    _wf(db, workflow_id)
    rows = db.execute(
        select(models.BusinessRule).where(models.BusinessRule.workflow_id == workflow_id)
    ).scalars().all()
    return {"rules": [
        {
            "rule_id": r.rule_id, "name": r.name, "category": r.category,
            "criticality": r.criticality, "operator": r.operator, "threshold": r.threshold,
            "discount_rate": r.discount_rate, "evidence_ids": r.evidence_ids,
            "confidence": r.confidence, "confidence_factors": r.confidence_factors,
            "confidence_band": r.confidence_band, "status": r.status, "impact": r.impact,
        } for r in rows
    ]}


@router.get("/workflows/{workflow_id}/conflicts")
def list_conflicts(workflow_id: str, db: Session = Depends(get_db)):
    _wf(db, workflow_id)
    rows = db.execute(
        select(models.Conflict).where(models.Conflict.workflow_id == workflow_id)
    ).scalars().all()
    return {"conflicts": [
        {
            "description": c.description, "evidence_ids": c.evidence_ids,
            "rule_ids": c.rule_ids, "divergence_point": c.divergence_point,
            "financial_impact": c.financial_impact, "status": c.status,
            "resolution_approval": c.resolution_approval,
            "resolved_at": c.resolved_at.isoformat() if c.resolved_at else None,
        } for c in rows
    ]}


@router.get("/workflows/{workflow_id}/source-files")
def list_source_files(workflow_id: str, db: Session = Depends(get_db)):
    _wf(db, workflow_id)
    rows = db.execute(
        select(models.SourceFile).where(models.SourceFile.workflow_id == workflow_id)
    ).scalars().all()
    return {"files": [
        {
            "path": s.path, "language": s.language, "size_bytes": s.size_bytes,
            "origin": s.origin, "checksum": s.checksum[:12] + "…",
        } for s in rows
    ]}


@router.get("/workflows/{workflow_id}/source-files/content")
def source_file_content(workflow_id: str, path: str, db: Session = Depends(get_db)):
    _wf(db, workflow_id)
    s = db.execute(
        select(models.SourceFile)
        .where(models.SourceFile.workflow_id == workflow_id)
        .where(models.SourceFile.path == path)
    ).scalar_one_or_none()
    if not s:
        raise HTTPException(404, "file not found")
    return {"path": s.path, "language": s.language, "content": s.content}


@router.post("/workflows/{workflow_id}/upload")
async def upload_source(
    workflow_id: str, file: UploadFile = File(...), db: Session = Depends(get_db)
):
    wf = _wf(db, workflow_id)
    name = file.filename or "upload"
    ext = "." + name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in settings.ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(415, f"unsupported file type {ext or '(none)'}")
    content = (await file.read()).decode("utf-8", errors="replace")
    if len(content.encode("utf-8")) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(413, "file exceeds the 1 MB upload limit")
    db.add(
        models.SourceFile(
            workflow_id=workflow_id,
            path=f"uploads/{name}",
            language="python" if ext == ".py" else "sql" if ext == ".sql" else "config",
            content=content,
            size_bytes=len(content.encode("utf-8")),
            origin="upload",
        )
    )
    db.commit()
    return {"uploaded": name, "note": "Run discovery again to analyse the new file."}


@router.get("/workflows/{workflow_id}/spec")
def get_spec(workflow_id: str, db: Session = Depends(get_db)):
    _wf(db, workflow_id)
    s = db.execute(
        select(models.Specification).where(models.Specification.workflow_id == workflow_id)
    ).scalars().first()
    if not s:
        raise HTTPException(404, "no specification; approve the conflict first")
    return {"spec_id": s.spec_id, "rule_id": s.rule_id, "approval_id": s.approval_id,
            "version": s.version, "body": s.body, "status": s.status,
            "created_at": s.created_at.isoformat()}


@router.get("/workflows/{workflow_id}/component")
def get_component(workflow_id: str, db: Session = Depends(get_db)):
    _wf(db, workflow_id)
    c = db.execute(
        select(models.Component).where(models.Component.workflow_id == workflow_id)
    ).scalars().first()
    if not c:
        raise HTTPException(404, "no architecture; run the Architecture Agent first")
    return {"comp_id": c.comp_id, "spec_id": c.spec_id, "name": c.name,
            "boundary": c.boundary, "detail": c.detail}


@router.get("/workflows/{workflow_id}/changes")
def list_changes(workflow_id: str, db: Session = Depends(get_db)):
    _wf(db, workflow_id)
    rows = db.execute(
        select(models.Change).where(models.Change.workflow_id == workflow_id)
    ).scalars().all()
    return {"changes": [
        {
            "change_id": c.change_id, "spec_id": c.spec_id, "branch": c.branch,
            "summary": c.summary, "status": c.status, "review_status": c.review_status,
            "defect_mode": c.defect_mode, "code": c.code,
            "created_at": c.created_at.isoformat(),
        } for c in rows
    ]}


@router.get("/workflows/{workflow_id}/test-runs")
def list_test_runs(workflow_id: str, db: Session = Depends(get_db)):
    _wf(db, workflow_id)
    rows = db.execute(
        select(models.TestRun).where(models.TestRun.workflow_id == workflow_id)
    ).scalars().all()
    return {"test_runs": [
        {
            "run_id": t.run_id, "change_id": t.change_id, "passed": t.passed,
            "failed": t.failed, "status": t.status, "cases": t.cases, "report": t.report,
            "created_at": t.created_at.isoformat(),
        } for t in rows
    ]}


@router.get("/workflows/{workflow_id}/defects")
def list_defects(workflow_id: str, db: Session = Depends(get_db)):
    _wf(db, workflow_id)
    rows = db.execute(
        select(models.Defect).where(models.Defect.workflow_id == workflow_id)
    ).scalars().all()
    return {"defects": [
        {"defect_id": d.defect_id, "change_id": d.change_id, "test_case": d.test_case,
         "severity": d.severity, "description": d.description, "status": d.status}
        for d in rows
    ]}


@router.get("/workflows/{workflow_id}/governance-records")
def list_governance(workflow_id: str, db: Session = Depends(get_db)):
    _wf(db, workflow_id)
    rows = db.execute(
        select(models.GovernanceRecord)
        .where(models.GovernanceRecord.workflow_id == workflow_id)
        .order_by(models.GovernanceRecord.id.desc())
    ).scalars().all()
    return {"records": [
        {"gov_id": g.gov_id, "checks": g.checks, "release_ready": g.release_ready,
         "missing": g.missing, "created_at": g.created_at.isoformat()}
        for g in rows
    ]}


# ------------------------------------------------------------------ traceability


@router.get("/workflows/{workflow_id}/traceability")
def traceability(workflow_id: str, db: Session = Depends(get_db)):
    _wf(db, workflow_id)
    ev = db.execute(select(models.Evidence).where(models.Evidence.workflow_id == workflow_id)).scalars().all()
    rules = db.execute(select(models.BusinessRule).where(models.BusinessRule.workflow_id == workflow_id)).scalars().all()
    apr = db.execute(select(models.Approval).where(models.Approval.workflow_id == workflow_id)).scalars().all()
    spec = db.execute(select(models.Specification).where(models.Specification.workflow_id == workflow_id)).scalars().all()
    comp = db.execute(select(models.Component).where(models.Component.workflow_id == workflow_id)).scalars().all()
    chg = db.execute(select(models.Change).where(models.Change.workflow_id == workflow_id)).scalars().all()
    tr = db.execute(select(models.TestRun).where(models.TestRun.workflow_id == workflow_id)).scalars().all()
    gov = db.execute(select(models.GovernanceRecord).where(models.GovernanceRecord.workflow_id == workflow_id)).scalars().all()

    chains = []
    for r in rules:
        link = {
            "rule_id": r.rule_id,
            "name": r.name,
            "status": r.status,
            "evidence": [
                {
                    "evidence_id": e.evidence_id,
                    "file": e.file_path,
                    "lines": f"{e.start_line}-{e.end_line}",
                    "kind": e.kind,
                    "description": e.description,
                }
                for e in ev if e.evidence_id in (r.evidence_ids or [])
            ],
            "approval": [
                {"approval_id": a.approval_id, "decision": a.decision, "approver": a.approver,
                 "created_at": a.created_at.isoformat()}
                for a in apr if a.subject_id == r.rule_id
            ],
            "specification": [
                {"spec_id": s.spec_id} for s in spec if s.rule_id == r.rule_id
            ],
            "component": [
                {"comp_id": c.comp_id} for c in comp if c.spec_id in [s.spec_id for s in spec if s.rule_id == r.rule_id]
            ],
            "changes": [
                {"change_id": ch.change_id, "branch": ch.branch, "status": ch.status}
                for ch in chg if ch.spec_id in [s.spec_id for s in spec if s.rule_id == r.rule_id]
            ],
            "test_results": [
                {"run_id": t.run_id, "status": t.status, "passed": t.passed, "failed": t.failed}
                for t in tr
            ],
            "governance": [
                {"gov_id": g.gov_id, "release_ready": g.release_ready} for g in gov
            ],
        }
        missing = []
        if not link["evidence"]:
            missing.append("evidence")
        if not link["approval"]:
            missing.append("approval")
        if not link["specification"]:
            missing.append("specification")
        if not link["changes"]:
            missing.append("change")
        if not link["test_results"]:
            missing.append("test-results")
        link["missing_links"] = missing
        chains.append(link)
    return {"chains": chains}


# ------------------------------------------------------------------ agents / audit


@router.get("/agents")
def agents_overview(db: Session = Depends(get_db)):
    wf = db.execute(select(models.Workflow).order_by(models.Workflow.id.desc())).scalars().first()
    runs: list[models.AgentRun] = []
    if wf:
        runs = db.execute(
            select(models.AgentRun).where(models.AgentRun.workflow_id == wf.workflow_id)
            .order_by(models.AgentRun.id)
        ).scalars().all()
    by_agent: dict[str, list[models.AgentRun]] = {}
    for r in runs:
        by_agent.setdefault(r.agent, []).append(r)
    out = []
    for a in AGENTS:
        agent_runs = by_agent.get(a["key"], [])
        last = agent_runs[-1] if agent_runs else None
        out.append(
            {
                **a,
                "current_status": last.status if last else "not_executed",
                "last_execution": (
                    {
                        "status": last.status,
                        "started_at": last.started_at.isoformat(),
                        "finished_at": last.finished_at.isoformat() if last.finished_at else None,
                        "input": last.input_ref,
                        "output": last.output_ref,
                        "error": last.error,
                    }
                    if last
                    else None
                ),
                "execution_count": len(agent_runs),
            }
        )
    return {"agents": out}


@router.get("/audit")
def audit_events(db: Session = Depends(get_db), limit: int = 100):
    rows = db.execute(
        select(models.AuditEvent).order_by(models.AuditEvent.id.desc()).limit(min(limit, 500))
    ).scalars().all()
    return {"events": [
        {
            "workflow_id": e.workflow_id, "actor": e.actor, "action": e.action,
            "detail": e.detail, "created_at": e.created_at.isoformat(),
        } for e in rows
    ]}


# ------------------------------------------------------------------ dashboard


@router.get("/dashboard/metrics")
def dashboard_metrics(db: Session = Depends(get_db)):
    workflows = db.execute(select(models.Workflow)).scalars().all()
    active = [w for w in workflows if w.status == "in_progress"]
    evidence = db.execute(select(models.Evidence)).scalars().all()
    rules = db.execute(select(models.BusinessRule)).scalars().all()
    conflicts = db.execute(select(models.Conflict)).scalars().all()
    unresolved = [c for c in conflicts if c.status == "unresolved"]
    specs = db.execute(select(models.Specification)).scalars().all()
    changes = db.execute(select(models.Change)).scalars().all()
    test_runs = db.execute(select(models.TestRun)).scalars().all()
    passed = sum(t.passed for t in test_runs)
    failed = sum(t.failed for t in test_runs)
    gov = db.execute(
        select(models.GovernanceRecord).order_by(models.GovernanceRecord.id.desc())
    ).scalars().all()
    release_ready = bool(gov and gov[0].release_ready)
    recent = [
        {
            "workflow_id": w.workflow_id, "name": w.name, "stage": w.stage,
            "status": w.status, "updated_at": w.updated_at.isoformat(),
        }
        for w in sorted(workflows, key=lambda x: x.updated_at, reverse=True)[:8]
    ]
    return {
        "total_workflows": len(workflows),
        "active_workflows": len(active),
        "discovered_evidence": len(evidence),
        "extracted_rules": len(rules),
        "unresolved_conflicts": len(unresolved),
        "approved_specifications": len(specs),
        "generated_changes": len(changes),
        "tests_passed": passed,
        "tests_failed": failed,
        "release_ready": release_ready,
        "recent_workflows": recent,
    }
