# Evaluator Demo Walkthrough (5–10 minutes)

> Run the backend (`uvicorn`, port 8000) and frontend (`npm run dev`, port
> 5173) first — see README for exact commands. No API keys needed.

1. **Dashboard → “Load Demo Scenario”.** This ingests the synthetic legacy
   sample, runs Discovery and the Knowledge Agent, and stops at the
   approval gate. Dashboard metrics now come from the real database.

2. **Legacy Repository Explorer.** Inspect the source inventory
   (`order_pricing.py`, `billing_rules.sql`, `order_status.py`,
   `shipment_config.ini`), open any file, and review evidence records with
   IDs and line references. All samples are clearly labeled synthetic.

3. **Business Rules.** See both candidate rules with confidence factors and
   the **unresolved critical conflict**: application code uses
   `quantity > 100`, the SQL procedure uses `quantity >= 100`; at quantity
   100 the totals differ by ₹1,000. Transformation is blocked.

4. **Modernization Workspace (before approval).** Click “Generate
   implementation” — the request is **refused (409)** by the policy engine.
   This demonstrates the block.

5. **Business Rules → “Open approval interface”.** Compare both evidence
   excerpts, select `quantity > 100`, enter a reviewer label and rationale
   (≥10 chars), submit. The specification SPEC-001 is generated.

6. **Workspace → “Propose architecture”** to view the target pricing
   component and its REST contract, then **“Generate implementation”**
   (normal mode). Inspect the generated Decimal-based code and change ID.

7. **Parity & Assurance Lab → “Run Validation Agent”.** All five boundary
   cases plus 40 randomized regressions plus 200-record data parity execute
   against the real implementations. All PASS; download the JSON report.

8. **Traceability Studio.** Follow the full chain EVD → RULE → APR → SPEC
   → COMP → CHG → RES → GOV; no missing links.

9. **Governance & Audit Centre → “Run Governance Agent”.** All checks pass
   except **Human release approval** — release is blocked. Enter a release
   approver and rationale and approve; the workflow becomes RELEASE_READY.
   Review the audit event history.

10. **Failed-test demo.** Dashboard → “Load Demo Scenario” (a fresh
    workflow, blocked again) → approve as before → Workspace → generate
    with **“Inject deliberate defect”** → run Validation: the case at
    quantity 100 FAILS, a critical defect opens, and the release approval
    is refused (409). The gate demonstrably blocks the release.

11. **Reset.** Dashboard → “Reset Demo” clears the data safely.
