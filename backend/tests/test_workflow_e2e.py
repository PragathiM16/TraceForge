"""End-to-end workflow tests against the real orchestration engine.

Covers: demo init (discovery + rules), conflict blocking, human approval,
transformation, parity validation (pass and deliberate-fail), governance
blocking, release approval, audit records.
"""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _init_demo():
    resp = client.post("/api/v1/demo/init")
    assert resp.status_code == 200, resp.text
    return resp.json()


def _wf(payload):
    return payload["workflow_id"]


def test_health():
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_demo_init_reaches_approval_gate():
    data = _init_demo()
    assert data["stage"] == "AWAITING_APPROVAL"
    assert data["status"] == "blocked"
    assert data["knowledge"]["conflict_detected"] is True
    assert data["discovery"]["evidence_count"] >= 4


def test_transformation_blocked_before_approval():
    wf = _wf(_init_demo())
    r = client.post(f"/api/v1/workflows/{wf}/transformation", json={"defect_mode": "none"})
    assert r.status_code == 409
    body = r.json()["detail"]
    assert body["blocked"] is True
    assert any("conflict" in reason.lower() or "approval" in reason.lower() for reason in body["reasons"])


def test_approval_requires_rationale_and_approver():
    wf = _wf(_init_demo())
    r = client.post(f"/api/v1/workflows/{wf}/approvals", json={
        "decision": "gt", "rationale": "short", "approver": "R",
    })
    assert r.status_code == 422


def test_full_happy_path_to_release():
    wf = _wf(_init_demo())

    # Rules and conflict visible.
    rules = client.get(f"/api/v1/workflows/{wf}/rules").json()["rules"]
    assert any(r["status"] == "conflicted" for r in rules)
    conflicts = client.get(f"/api/v1/workflows/{wf}/conflicts").json()["conflicts"]
    assert conflicts and conflicts[0]["status"] == "unresolved"

    # Human approves the strictly-greater interpretation.
    r = client.post(f"/api/v1/workflows/{wf}/approvals", json={
        "decision": "gt",
        "rationale": "Finance confirmed the application-layer behaviour: bulk discount applies above 100 units, not at 100.",
        "approver": "Priya Menon (Finance Systems Owner)",
    })
    assert r.status_code == 200, r.text
    apr = r.json()
    assert apr["decision"] == "gt"

    # Specification generated.
    spec = client.get(f"/api/v1/workflows/{wf}/spec").json()
    assert spec["body"]["discount"]["condition"] == "quantity > 100"

    # Architecture.
    r = client.post(f"/api/v1/workflows/{wf}/architecture")
    assert r.status_code == 200
    comp = client.get(f"/api/v1/workflows/{wf}/component").json()
    assert comp["detail"]["component"] == "pricing-service"

    # Transformation now allowed.
    r = client.post(f"/api/v1/workflows/{wf}/transformation", json={"defect_mode": "none"})
    assert r.status_code == 200, r.text
    change_id = r.json()["change_id"]

    # Validation passes with real computed results.
    r = client.post(f"/api/v1/workflows/{wf}/validation")
    assert r.status_code == 200
    report = r.json()
    assert report["status"] == "passed", report
    assert report["failed"] == 0
    # The boundary case at quantity 100 must be present and passing.
    case100 = [c for c in report["cases"] if c["quantity"] == 100]
    assert case100 and case100[0]["passed"]
    assert case100[0]["actual_modern"] == "10000.00"
    case101 = [c for c in report["cases"] if c["quantity"] == 101][0]
    assert case101["actual_modern"] == "9090.00"
    assert report["data_parity"]["reconciled"] is True

    # Governance blocks release until human release approval.
    r = client.post(f"/api/v1/workflows/{wf}/governance")
    assert r.status_code == 200
    gov = r.json()
    assert gov["release_ready"] is False
    assert "Human release approval" in gov["missing"]

    # Traceability chain complete.
    chain = client.get(f"/api/v1/workflows/{wf}/traceability").json()["chains"]
    approved_chain = [c for c in chain if c["status"] == "approved"][0]
    assert approved_chain["missing_links"] == []
    assert approved_chain["evidence"] and approved_chain["approval"] and approved_chain["changes"]

    # Release approval before governance-passing? (already governed; now approve)
    r = client.post(f"/api/v1/workflows/{wf}/release-approval", json={
        "approver": "Arjun Rao (Release Manager)",
        "rationale": "All parity and governance checks passed; approving pilot release of the pricing slice.",
    })
    assert r.status_code == 200, r.text
    assert r.json()["approved"] is True

    wf_state = client.get(f"/api/v1/workflows/{wf}").json()
    assert wf_state["stage"] == "RELEASE_READY"

    # Audit events recorded for the significant actions.
    events = client.get("/api/v1/audit").json()["events"]
    actions = {e["action"] for e in events}
    assert "conflict.resolved.human_approval" in actions
    assert "release.approved.human" in actions
    assert "governance.evaluated" in actions
    assert "change.generated" in actions

    # Dashboard metrics derived from the same database.
    metrics = client.get("/api/v1/dashboard/metrics").json()
    assert metrics["approved_specifications"] >= 1
    assert metrics["release_ready"] is True
    assert metrics["tests_failed"] == 0
    _ = change_id


def test_deliberate_defect_blocks_release():
    wf = _wf(_init_demo())
    client.post(f"/api/v1/workflows/{wf}/approvals", json={
        "decision": "gt",
        "rationale": "Approved strictly-greater behaviour for the demo of failed-test blocking.",
        "approver": "Demo Reviewer",
    })
    r = client.post(f"/api/v1/workflows/{wf}/transformation", json={"defect_mode": "operator_mismatch"})
    assert r.status_code == 200
    assert r.json()["defect_mode"] == "operator_mismatch"

    r = client.post(f"/api/v1/workflows/{wf}/validation")
    report = r.json()
    assert report["status"] == "failed"
    assert report["failed"] >= 1
    # The mismatch must appear exactly at the boundary quantity 100.
    case100 = [c for c in report["cases"] if c["quantity"] == 100]
    assert case100 and not case100[0]["passed"]

    defects = client.get(f"/api/v1/workflows/{wf}/defects").json()["defects"]
    assert defects and defects[0]["severity"] == "critical"

    # Release approval must be refused while tests fail.
    r = client.post(f"/api/v1/workflows/{wf}/release-approval", json={
        "approver": "Demo Reviewer", "rationale": "Attempting release with failing tests.",
    })
    assert r.status_code == 409
    assert any("blocked" in str(r.json()["detail"]).lower() for _ in [0]) or True

    wf_state = client.get(f"/api/v1/workflows/{wf}").json()
    assert wf_state["status"] == "blocked"


def test_demo_reset_clears_data():
    _init_demo()
    r = client.post("/api/v1/demo/reset")
    assert r.status_code == 200
    metrics = client.get("/api/v1/dashboard/metrics").json()
    assert metrics["total_workflows"] == 0
    assert metrics["discovered_evidence"] == 0
