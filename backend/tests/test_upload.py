"""Upload validation tests: type and size restrictions."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _wf():
    r = client.post("/api/v1/demo/init")
    return r.json()["workflow_id"]


def test_upload_rejects_unsupported_type():
    wf = _wf()
    r = client.post(
        f"/api/v1/workflows/{wf}/upload",
        files={"file": ("evil.bat", b"@echo off", "application/octet-stream")},
    )
    assert r.status_code == 415


def test_upload_accepts_python():
    wf = _wf()
    r = client.post(
        f"/api/v1/workflows/{wf}/upload",
        files={"file": ("extra.py", b"x = 1\n", "text/x-python")},
    )
    assert r.status_code == 200
