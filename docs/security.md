# Security

## What is implemented

- **Environment-based configuration** — all tunables and the optional Claude
  API key come from environment variables; `.env` is git-ignored and only
  `.env.example` (placeholders) is committed.
- **Input validation** — Pydantic schemas on every endpoint (approval
  decisions constrained to `gt|gte`, min-length rationale/approver, defect
  mode constrained).
- **Upload restrictions** — extension allow-list (`.py .sql .cfg .ini .txt
  .json`), 1 MB size cap, rejected types returned as HTTP 415/413.
- **Prompt-injection containment** — legacy/uploaded source is untrusted
  data: never executed, never placed in system prompts. The optional LLM
  adapter embeds extracted text in a user message with an explicit
  instruction to ignore embedded directives, and fails closed to
  deterministic mode.
- **Controlled code generation** — the Transformation Agent emits a
  fixed-structure template; the only executed artifact is the generated
  module imported via importlib from the isolated `generated_changes/`
  workspace. No unrestricted `eval`/`exec` on user input.
- **Agent least privilege** — discovery is read-only; agents hold no
  production credentials; no agent can approve artifacts or authorize
  release; the policy engine is deterministic and independent.
- **Audit trail** — append-only events for every significant action.

## Checks included

- `bandit` (static security lint) and `pip-audit` (dependency
  vulnerabilities) are listed in `backend/requirements.txt` and run in CI.
- Secrets: `detect-secrets` scan in CI; `.gitignore` excludes `.env`,
  database files, virtualenvs, build artifacts.

## Honest limitations (prototype scope)

- No authentication/authorization on the API (single-user local demo);
  reviewer identity is a user-entered label, not a verified identity.
- Local SQLite default has no TLS, hardening or backups.
- Static security checks are advisory; findings are not a production gate
  in this prototype (they are reported, not blocking).
- No rate limiting or DoS protection.
