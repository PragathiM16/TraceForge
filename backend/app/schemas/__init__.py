"""Pydantic request/response schemas (API v1)."""
from __future__ import annotations

from pydantic import BaseModel, Field


class ApprovalRequest(BaseModel):
    decision: str = Field(..., pattern="^(gt|gte)$")
    rationale: str = Field(..., min_length=10, max_length=2000)
    approver: str = Field(..., min_length=2, max_length=120)


class ReleaseApprovalRequest(BaseModel):
    approver: str = Field(..., min_length=2, max_length=120)
    rationale: str = Field(..., min_length=10, max_length=2000)


class TransformationRequest(BaseModel):
    defect_mode: str = Field("none", pattern="^(none|operator_mismatch)$")


class ErrorResponse(BaseModel):
    error: str
    detail: str = ""
