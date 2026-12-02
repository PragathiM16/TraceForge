# Traceability Model

## Chain

```
Source Evidence (EVD-001…)
  → Business Rule (RULE-001…)
    → Human Approval (APR-001…)
      → Specification (SPEC-001…)
        → Target Component (COMP-001…)
          → Generated Change (CHG-001…)
            → Test Case / Run (TEST-001…, RES-001…)
              → Governance Record (GOV-001…)
                → Release Decision
```

Every artifact is a database entity with: stable human-readable ID, version,
description, source reference, creation timestamp, parent/dependent links,
status and approval state. Approvals are never overwritten — resolutions
create new records and the superseded variant is marked `superseded`
(preserved for audit).

## Completeness checking

The Governance Agent verifies for every critical rule: linked evidence,
recorded approval, generated specification, versioned change, a passing
test run, and executed governance. Missing links are surfaced explicitly
in the UI (Traceability Studio and Governance Centre) and block release.

## Audit events

Significant actions are appended to an immutable audit trail with actor,
action, JSON detail and timestamp: workflow creation, ingestion, discovery
completion, rule extraction, human conflict resolution, specification
generation, change generation, validation completion, governance
evaluation, release approval (and rejection).
