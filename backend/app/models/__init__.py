"""Persistent entity model for TraceForge.

Every artifact carries a stable human-readable ID (EVD-001, RULE-001, ...)
plus a numeric primary key, version, timestamps, status and links to parent
artifacts so the full traceability chain can be navigated.
"""
from __future__ import annotations

import datetime as dt

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


class Workflow(Base):
    __tablename__ = "workflows"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workflow_id: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200), default="Pricing modernization")
    stage: Mapped[str] = mapped_column(String(40), default="CREATED")
    status: Mapped[str] = mapped_column(String(20), default="in_progress")
    # blocked_reason is set by the deterministic policy engine.
    blocked_reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)
    error: Mapped[str] = mapped_column(Text, default="")

    agent_runs: Mapped[list["AgentRun"]] = relationship(back_populates="workflow", cascade="all, delete-orphan")


class AgentRun(Base):
    __tablename__ = "agent_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflows.workflow_id"), index=True)
    agent: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    started_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)
    finished_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    input_ref: Mapped[str] = mapped_column(Text, default="")
    output_ref: Mapped[str] = mapped_column(Text, default="")
    error: Mapped[str] = mapped_column(Text, default="")

    workflow: Mapped[Workflow] = relationship(back_populates="agent_runs")


class SourceFile(Base):
    __tablename__ = "source_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflows.workflow_id"), index=True)
    path: Mapped[str] = mapped_column(String(300))
    language: Mapped[str] = mapped_column(String(30))
    content: Mapped[str] = mapped_column(Text)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    origin: Mapped[str] = mapped_column(String(20), default="demo")  # demo | upload
    checksum: Mapped[str] = mapped_column(String(64), default="")


class Evidence(Base):
    __tablename__ = "evidence"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    evidence_id: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflows.workflow_id"), index=True)
    file_path: Mapped[str] = mapped_column(String(300))
    start_line: Mapped[int] = mapped_column(Integer)
    end_line: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(40))  # python | sql | config | dependency
    description: Mapped[str] = mapped_column(Text)
    excerpt: Mapped[str] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)


class BusinessRule(Base):
    __tablename__ = "business_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rule_id: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflows.workflow_id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(60), default="pricing")
    criticality: Mapped[str] = mapped_column(String(20), default="critical")
    operator: Mapped[str | None] = mapped_column(String(10), nullable=True)  # > or >=
    threshold: Mapped[str | None] = mapped_column(Integer, nullable=True)
    discount_rate: Mapped[str | None] = mapped_column(Float, nullable=True)
    evidence_ids: Mapped[list] = mapped_column(JSON, default=list)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    confidence_factors: Mapped[dict] = mapped_column(JSON, default=dict)
    confidence_band: Mapped[str] = mapped_column(String(20), default="low")
    status: Mapped[str] = mapped_column(String(30), default="candidate")
    # candidate | conflicted | approved | rejected
    impact: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)


class Conflict(Base):
    __tablename__ = "conflicts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflows.workflow_id"), index=True)
    description: Mapped[str] = mapped_column(Text)
    evidence_ids: Mapped[list] = mapped_column(JSON, default=list)
    rule_ids: Mapped[list] = mapped_column(JSON, default=list)
    divergence_point: Mapped[str] = mapped_column(Text, default="")
    financial_impact: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="unresolved")  # unresolved | resolved
    resolution_approval: Mapped[str | None] = mapped_column(String(20), nullable=True)
    resolved_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    approval_id: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflows.workflow_id"), index=True)
    subject_type: Mapped[str] = mapped_column(String(30), default="business_rule")
    subject_id: Mapped[str] = mapped_column(String(20))
    decision: Mapped[str] = mapped_column(String(30))
    rationale: Mapped[str] = mapped_column(Text)
    approver: Mapped[str] = mapped_column(String(120))
    evidence_ids: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)


class Specification(Base):
    __tablename__ = "specifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    spec_id: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflows.workflow_id"), index=True)
    rule_id: Mapped[str] = mapped_column(String(20))
    approval_id: Mapped[str] = mapped_column(String(20))
    version: Mapped[int] = mapped_column(Integer, default=1)
    body: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="approved")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)


class Component(Base):
    __tablename__ = "components"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    comp_id: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflows.workflow_id"), index=True)
    spec_id: Mapped[str] = mapped_column(String(20))
    name: Mapped[str] = mapped_column(String(200))
    boundary: Mapped[str] = mapped_column(String(200))
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)


class Change(Base):
    __tablename__ = "changes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    change_id: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflows.workflow_id"), index=True)
    spec_id: Mapped[str] = mapped_column(String(20))
    branch: Mapped[str] = mapped_column(String(120), default="")
    code: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(30), default="proposed")
    review_status: Mapped[str] = mapped_column(String(30), default="pending_human_review")
    defect_mode: Mapped[str] = mapped_column(String(40), default="none")  # none | operator_mismatch
    review_record: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)


class TestRun(Base):
    __tablename__ = "test_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflows.workflow_id"), index=True)
    change_id: Mapped[str] = mapped_column(String(20))
    passed: Mapped[int] = mapped_column(Integer, default=0)
    failed: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending | passed | failed
    cases: Mapped[list] = mapped_column(JSON, default=list)
    report: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)


class Defect(Base):
    __tablename__ = "defects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    defect_id: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflows.workflow_id"), index=True)
    change_id: Mapped[str] = mapped_column(String(20), default="")
    test_case: Mapped[str] = mapped_column(String(120))
    severity: Mapped[str] = mapped_column(String(20), default="critical")
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="open")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)


class GovernanceRecord(Base):
    __tablename__ = "governance_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    gov_id: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    workflow_id: Mapped[str] = mapped_column(ForeignKey("workflows.workflow_id"), index=True)
    checks: Mapped[list] = mapped_column(JSON, default=list)
    release_ready: Mapped[bool] = mapped_column(Boolean, default=False)
    missing: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workflow_id: Mapped[str] = mapped_column(String(40), index=True)
    actor: Mapped[str] = mapped_column(String(120))
    action: Mapped[str] = mapped_column(String(120))
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)
