# Agent Design

Six deterministic agents coordinate under a central orchestrator
(`app/orchestration/engine.py`). An optional Claude API adapter exists for
LLM-assisted summaries but the entire workflow runs without it.

## Execution principles

- Agents produce **hypotheses** (candidate artifacts). Nothing becomes an
  approved artifact without deterministic checks plus human approval.
- The **policy engine** (`app/governance/policy.py`) is independent code that
  the agents cannot influence: it blocks transformation on unresolved
  critical conflicts or missing approvals, and blocks release on failing
  tests, incomplete traceability or missing governance.
- Approvals can only be created through the human API endpoints, which
  require an approver label and a rationale. No agent can approve its own
  or any artifact.

## Agent inventory

| # | Agent | Key responsibility | Hard limits |
|---|-------|-------------------|------------|
| 1 | Discovery | Parse supplied source (AST for Python, sqlparse/regex for SQL), extract evidence with stable IDs and line refs, report unsupported file types | Read-only; no production writes; cannot approve |
| 2 | Business Knowledge | Reconstruct candidate rules, score confidence, detect conflicting evidence | Cannot approve critical rules; must block unresolved conflicts |
| 3 | Architecture | Propose target component, API contract, boundaries, Strangler Fig plan | Design proposals only |
| 4 | Transformation | Generate modern pricing code (Decimal) into an isolated change workspace/branch | Cannot transform unresolved rules; no production credentials; cannot merge/authorize |
| 5 | Validation | Execute boundary/regression/data-parity/performance checks comparing legacy baseline vs generated implementation | Test env only; failed critical checks block release |
| 6 | Governance | Traceability, policy and approval verification; audit events; release readiness | Cannot approve its own work or bypass humans |

Each agent run is persisted (`agent_runs`): status, input/output references,
timestamps, errors. The UI shows only these real records.

## Confidence model

`C = 0.30S + 0.30A + 0.25V + 0.15K` (source reliability, agreement,
verification, context completeness; normalized 0–1). Bands: high ≥ 0.90,
medium ≥ 0.70, else low. It is a heuristic engineering index, not a
calibrated probability, and it never substitutes for approval.

## Safety

- Uploaded/legacy source text is treated as **untrusted data**: it is stored,
  displayed and pattern-matched, never executed or injected into system
  prompts. The optional LLM adapter sends extracted text inside a user
  message with an explicit instruction not to follow embedded directives
  (prompt-injection containment).
- Generated change code is template-produced with fixed structure and
  written to `backend/generated_changes/CHG-xxx/`, then imported for
  validation. No unrestricted `eval` is used anywhere.
