"""Tests for main.py — FastAPI webhook. No real API calls."""
import pytest, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient


# ── helpers ──────────────────────────────────────────────────────────────────

def make_text_payload(phone="972501234567", text="שלום"):
    return {
        "typeWebhook": "incomingMessageReceived",
        "senderData": {"chatId": f"{phone}@c.us", "senderName": "ישראל"},
        "messageData": {"typeMessage": "textMessage",
                        "textMessageData": {"textMessage": text}},
    }

def make_image_payload(phone="972501234567", url="https://example.com/id.jpg"):
    return {
        "typeWebhook": "incomingMessageReceived",
        "senderData": {"chatId": f"{phone}@c.us", "senderName": "ישראל"},
        "messageData": {
            "typeMessage": "imageMessage",
            "fileMessageData": {"downloadUrl": url, "caption": ""},
        },
    }

def make_app(tmp_path):
    """Import main fresh so SESSION_DIR points to tmp_path."""
    import importlib
    os.environ["SESSION_DIR"] = str(tmp_path)
    os.environ["GREENAPI_INSTANCE_ID"] = "test123"
    os.environ["GREENAPI_TOKEN"] = "testtoken"
    os.environ["GEMINI_API_KEY"] = "testkey"
    os.environ["AGENT_NAME"] = "סוכן בדיקה"
    os.environ["AGENT_EMAIL"] = "agent@test.com"
    import main as m
    importlib.reload(m)
    return TestClient(m.app)


# ── tests ─────────────────────────────────────────────────────────────────────

def test_health_check(tmp_path):
    client = make_app(tmp_path)
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_non_message_webhook_returns_ok(tmp_path):
    client = make_app(tmp_path)
    with patch("main.wa.send_text"):
        r = client.post("/webhook", json={"typeWebhook": "outgoingMessageReceived"})
    assert r.status_code == 200

def test_first_text_message_sends_greeting(tmp_path):
    client = make_app(tmp_path)
    phone = "972501234567"
    with patch("main.wa.send_text"):
        client.get(f"/activate/{phone}")  # pre-activate
    with patch("main.wa.send_text") as mock_send, \
         patch("main.wa.download_file", return_value=b""):
        r = client.post("/webhook", json=make_text_payload(phone=phone, text="היי"))
    assert r.status_code == 200
    assert mock_send.called

def test_image_message_triggers_ocr(tmp_path):
    client = make_app(tmp_path)
    phone = "972501234567"
    with patch("main.wa.send_text"):
        client.get(f"/activate/{phone}")  # pre-activate
    ocr_result = {
        "first_name": "ישראל", "last_name": "ישראלי",
        "id_number": "123456789", "birth_date": "01/01/1990",
        "gender": "זכר", "city": "תל אביב", "street": "הרצל", "house_number": "5",
    }
    with patch("main.wa.send_text") as mock_send, \
         patch("main.wa.download_file", return_value=b"fake_img"), \
         patch("main.extract_id_fields", return_value=ocr_result):
        r = client.post("/webhook", json=make_image_payload(phone=phone))
    assert r.status_code == 200
    assert mock_send.called

def test_image_ocr_prefills_answers(tmp_path):
    client = make_app(tmp_path)
    phone = "972509999999"
    with patch("main.wa.send_text"):
        client.get(f"/activate/{phone}")  # pre-activate
    ocr_result = {
        "first_name": "ישראל", "last_name": "ישראלי",
        "id_number": "123456789", "birth_date": "01/01/1990",
        "gender": "זכר", "city": "תל אביב", "street": "הרצל", "house_number": "5",
    }
    from session_manager import SessionManager
    with patch("main.wa.send_text"), \
         patch("main.wa.download_file", return_value=b"fake_img"), \
         patch("main.extract_id_fields", return_value=ocr_result):
        client.post("/webhook", json=make_image_payload(phone=phone))

    sm = SessionManager(storage_dir=str(tmp_path))
    session = sm.get_or_create(phone)
    assert session.answers.get("first_name") == "ישראל"
    assert session.answers.get("id_number") == "123456789"

def test_answer_advances_questionnaire(tmp_path):
    client = make_app(tmp_path)
    phone = "972508888888"
    ocr_result = {k: "" for k in ["first_name","last_name","id_number","birth_date","gender","city","street","house_number"]}

    with patch("main.wa.send_text"):
        client.get(f"/activate/{phone}")  # pre-activate
    with patch("main.wa.send_text"), \
         patch("main.wa.download_file", return_value=b"img"), \
         patch("main.extract_id_fields", return_value=ocr_result):
        client.post("/webhook", json=make_image_payload(phone=phone))

    # Now send an answer
    with patch("main.wa.send_text") as mock_send:
        r = client.post("/webhook", json=make_text_payload(phone=phone, text="ישראל"))
    assert r.status_code == 200
    assert mock_send.called

def test_webhook_ignores_group_messages(tmp_path):
    client = make_app(tmp_path)
    payload = {
        "typeWebhook": "incomingMessageReceived",
        "senderData": {"chatId": "972501234567@g.us", "senderName": "גרופ"},
        "messageData": {"typeMessage": "textMessage",
                        "textMessageData": {"textMessage": "hey"}},
    }
    with patch("main.wa.send_text") as mock_send:
        r = client.post("/webhook", json=payload)
    assert r.status_code == 200
    assert not mock_send.called
