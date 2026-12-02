# TraceForge

**TraceForge — Agentic Legacy Modernization & Assurance Platform**
*From Legacy Intelligence to Verified Transformation.*

A functional proof-of-concept demonstrating how a business-critical legacy
order-management application can be understood and modernized without
losing business rules, financial accuracy, data integrity or operational
continuity — using six specialized agents, a deterministic policy engine and
accountable human approval. The working vertical slice is the
**order-pricing module**.

> This is a functional prototype with synthetic demo data, not a
> production-ready system. Legacy sources are illustrative samples, not real
> company code. All external integrations are simulated or absent by design.

## Problem statement

Legacy modernization fails when AI-generated artifacts are trusted as facts.
TraceForge enforces the principle: **AI artifacts are hypotheses until
supported by source evidence, deterministic checks, tests and accountable
human approval.** Unresolved critical business-rule conflicts must visibly
block transformation and release.

## Key features

- Six deterministic agents (Discovery, Business Knowledge, Architecture,
  Transformation, Validation, Governance) under a state-machine orchestrator
- Deterministic policy engine independent of the agents (blocking gates)
- Confidence model `C = 0.30S + 0.30A + 0.25V + 0.15K` with visible factors
- Detection of the classic `>` vs `>=` pricing conflict with financial impact
- Human approval interface (identity, rationale, evidence, timestamps)
- Decimal-precise generated pricing service with boundary/regression/data
  parity/performance validation
- Persistent end-to-end traceability (EVD → RULE → APR → SPEC → COMP → CHG
  → TEST/RES → GOV) with missing-link detection
- Audit event trail; deliberate-defect mode proving failed tests block release
- Works fully offline in local deterministic mode; optional Claude API adapter

## Technology stack

React 18 + TypeScript + Vite (frontend) · Python 3.12 + FastAPI + Pydantic +
SQLAlchemy (backend) · PostgreSQL (Docker Compose; SQLite locally) · pytest +
Hypothesis + Decimal · Python AST + sqlparse for analysis · Bandit/pip-audit
for security checks · GitHub Actions CI.

## Repository structure

```
TraceForge/
├── frontend/            React + TypeScript + Vite app
├── backend/
│   ├── app/
│   │   ├── api/         REST routes (v1)
│   │   ├── agents/      agent registry + optional LLM adapter
│   │   ├── orchestration/ state-machine engine
│   │   ├── discovery/   source analysis
│   │   ├── knowledge/    rule extraction + conflict detection
│   │   ├── confidence/   confidence model
│   │   ├── transformation/ code generation
│   │   ├── validation/   parity engine
│   │   ├── governance/   policy engine + checks
│   │   ├── models/       SQLAlchemy entities
│   │   ├── schemas/      Pydantic schemas
│   │   ├── database/     session/init
│   │   └── core/         config + structured logging
│   └── tests/            pytest + Hypothesis suite
├── legacy_samples/      synthetic legacy pricing sample (demo evidence)
├── modernized_application/pricing_service/  reference modern slice
├── docs/                architecture, agents, traceability, security, demo
├── .github/workflows/    CI
├── docker-compose.yml   backend + PostgreSQL + frontend
└── .env.example
```

## Prerequisites

- Python 3.12+ (developed/verified on 3.13)
- Node.js 20+ and npm
- Git
- Docker (optional — only for the Compose/PostgreSQL setup)

## Installation & run (Windows / PowerShell)

```powershell
git clone https://github.com/PragathiM16/TraceForge.git
cd TraceForge

# Backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
$env:PYTHONPATH = "backend;."        # so app/ and legacy samples resolve
Set-Location backend
python -m uvicorn app.main:app --reload --port 8000
# Backend: http://127.0.0.1:8000  (API docs: /docs)

# Frontend (new PowerShell tab)
Set-Location c:\path\to\TraceForge\frontend
npm install
npm run dev
# Frontend: http://localhost:5173
```

No `.env` file is required — the app defaults to a local SQLite database and
local deterministic mode (no Claude API key). Optionally copy `.env.example`
to `.env` to point at PostgreSQL or enable the LLM adapter.

### Docker Compose (PostgreSQL variant)

```powershell
docker compose up --build
# frontend http://localhost:5173, API http://localhost:8000, Postgres 5432
```

## Environment configuration

See `.env.example`. `DATABASE_URL` (default local SQLite), optional
`CLAUDE_API_KEY`/`CLAUDE_MODEL` (LLM-assisted summaries only; the
deterministic workflow never depends on them), `GENERATED_ROOT` for the
isolated change workspace.

## Demo workflow

Open http://localhost:5173 → **Dashboard → “Load Demo Scenario”**, then
follow the 11-step walkthrough in `docs/demo_walkthrough.md` (conflict →
block → approve → architecture → transform → validate → traceability →
governance → release → deliberate-defect failure → reset). “Reset Demo”
clears demo data without touching source code or configuration.

## API documentation

Interactive OpenAPI docs at **http://127.0.0.1:8000/docs** (Swagger).
Main endpoint groups: health, dashboard metrics, demo init/reset, source
files/upload, discovery, evidence, rules, conflicts, approvals, workflow
stages (architecture/transformation/validation/governance), specification,
changes, test runs, defects, traceability, agents, audit, release approval.

## Test execution

```powershell
# Backend (from repo root, venv active)
$env:PYTHONPATH = "backend;."
.\.venv\Scripts\python -m pytest backend\tests -q

# Frontend type check + production build
Set-Location frontend ; npm run build ; Set-Location ..
```

Current status: **23 backend tests pass** (confidence model, discovery,
conflict detection, Hypothesis property parity, full end-to-end workflow
including blocking, approval, release and defect modes) and the frontend
TypeScript build passes.

## Security considerations

Environment-only secrets, upload allow-listing and size caps, untrusted
source treated as data (prompt-injection containment), isolated change
generation, restricted agent permissions, append-only audit trail. See
`docs/security.md` for scope and honest limitations (no real authn — the
reviewer identity is a label; API is single-user local).

## Implemented / simulated / optional

- **Implemented:** all six agents (deterministic), orchestrator, policy
  engine, confidence model, conflict detection, approval flow, spec
  generation, architecture proposal, code generation, validation (boundary,
  regression, data parity, basic performance), governance gating, traceability,
  audit, dashboard, full UI, tests, CI.
- **Simulated / illustrative:** the legacy application (synthetic samples),
  the pilot dataset, external integrations (none connected).
- **Optional:** Claude API adapter (disabled without a key); PostgreSQL via
  Compose (SQLite used locally); Git branch isolation is represented by the
  branch name on the change artifact (a full GitPython flow is out of scope
  for the single-file slice and documented as such).

## Known limitations

- Prototype for one pricing vertical slice; other modules are boundaries only.
- SQLite default (no Alembic migrations; `create_all` init — reliable for
  fresh starts, not a migration story).
- Reviewer identity is a self-entered label, not authenticated identity.
- Docker/Compose was not exercised in this environment (Docker not
  installed); the Compose files are provided and follow standard patterns.
- Performance test is a local benchmark, not a production SLA.

## Screenshots

Add genuine screenshots here after running the app (recommended:
dashboard, conflict approval, parity results, governance blocked/ready):

```
docs/screenshots/dashboard.png
docs/screenshots/approval.png
docs/screenshots/parity.png
docs/screenshots/governance.png
```

## License

MIT — see `LICENSE`.
