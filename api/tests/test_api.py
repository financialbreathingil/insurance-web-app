"""API tests — mocks the db module's singleton."""
import sys, os, uuid
from unittest.mock import MagicMock, patch
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest
from fastapi.testclient import TestClient

FAKE_AGENT = {
    "id": "agent-uuid-1", "slug": "test-agent",
    "first_name": "ישראל", "last_name": "ישראלי",
    "license_number": "12345", "company_agent_number": "67890",
    "agency_name": "סוכנות טסט", "phone": "050-1234567",
    "email": "agent@test.com", "logo_url": None,
}
FAKE_SUB_ID = str(uuid.uuid4())
FAKE_SUB = {
    "id": FAKE_SUB_ID, "agent_id": "agent-uuid-1",
    "status": "filling",
    "ocr_fields": {"first_name": "ישראל", "id_number": "123456789"},
    "form_fields": None, "client_name": None,
    "client_signature": None, "pdf_paths": None,
    "created_at": "2026-01-01T00:00:00",
}

def _make_mock_db():
    m = MagicMock()
    m.get_agent.return_value = FAKE_AGENT
    m.get_submission.return_value = FAKE_SUB
    m.list_submissions.return_value = [FAKE_SUB]
    m.create_submission.return_value = None
    m.update_submission.return_value = None
    return m

@pytest.fixture(autouse=True)
def mock_db(monkeypatch):
    mock = _make_mock_db()
    import db as db_module
    monkeypatch.setattr(db_module, "_db", mock)
    return mock

@pytest.fixture()
def client():
    from main import app
    return TestClient(app)

def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_get_agent(client):
    r = client.get("/api/agents/test-agent")
    assert r.status_code == 200
    d = r.json()
    assert d["first_name"] == "ישראל"
    assert "email" not in d  # hidden

def test_get_agent_not_found(client, mock_db):
    mock_db.get_agent.return_value = None
    r = client.get("/api/agents/nobody")
    assert r.status_code == 404

def test_list_submissions(client):
    r = client.get("/api/agents/test-agent/submissions")
    assert r.status_code == 200
    assert isinstance(r.json(), list)

def test_save_form(client):
    r = client.post(f"/api/submissions/{FAKE_SUB_ID}/form",
        json={"fields": {
            "first_name": "ישראל", "last_name": "ישראלי",
            "id_number": "123456789", "gender": "זכר",
            "birth_date": "01/01/1985", "mobile": "050-0000000",
            "email": "test@test.com", "city": "תל אביב",
            "street": "הרצל", "house_number": "1",
            "marital_status": "רווק", "employment_status": "שכיר",
        }})
    assert r.status_code == 200
    assert r.json()["ok"] is True

def test_save_form_missing_submission(client, mock_db):
    mock_db.get_submission.return_value = None
    r = client.post("/api/submissions/bad-id/form", json={"fields": {}})
    assert r.status_code == 404
