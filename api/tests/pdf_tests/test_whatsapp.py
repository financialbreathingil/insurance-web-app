"""Tests for WhatsApp Green API client — no real API calls."""
import pytest, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from unittest.mock import patch, MagicMock
from whatsapp import WhatsAppClient, format_phone, parse_incoming


def test_format_phone_adds_972():
    assert format_phone("0501234567") == "972501234567@c.us"

def test_format_phone_already_972():
    assert format_phone("972501234567") == "972501234567@c.us"

def test_format_phone_strips_dashes():
    assert format_phone("050-123-4567") == "972501234567@c.us"

def test_parse_incoming_text_message():
    payload = {
        "typeWebhook": "incomingMessageReceived",
        "senderData": {"chatId": "972501234567@c.us", "senderName": "ישראל"},
        "messageData": {"typeMessage": "textMessage", "textMessageData": {"textMessage": "שלום"}}
    }
    msg = parse_incoming(payload)
    assert msg["type"] == "text"
    assert msg["text"] == "שלום"
    assert msg["phone"] == "972501234567"

def test_parse_incoming_image_message():
    payload = {
        "typeWebhook": "incomingMessageReceived",
        "senderData": {"chatId": "972501234567@c.us", "senderName": "ישראל"},
        "messageData": {
            "typeMessage": "imageMessage",
            "fileMessageData": {"downloadUrl": "https://example.com/image.jpg", "caption": ""}
        }
    }
    msg = parse_incoming(payload)
    assert msg["type"] == "image"
    assert msg["url"] == "https://example.com/image.jpg"

def test_parse_incoming_ignores_non_message():
    payload = {"typeWebhook": "outgoingMessageReceived"}
    assert parse_incoming(payload) is None

def test_send_text_calls_api(monkeypatch):
    client = WhatsAppClient(instance_id="123", token="abc", agent_name="איתי קלר")
    mock_post = MagicMock(return_value=MagicMock(status_code=200, json=lambda: {"idMessage": "ok"}))
    monkeypatch.setattr("whatsapp.requests.post", mock_post)
    client.send_text("972501234567", "שלום")
    assert mock_post.called
    call_args = mock_post.call_args
    assert "שלום" in str(call_args)

def test_send_text_formats_greeting_with_agent_name(monkeypatch):
    client = WhatsAppClient(instance_id="123", token="abc", agent_name="משה לוי")
    mock_post = MagicMock(return_value=MagicMock(status_code=200, json=lambda: {"idMessage": "ok"}))
    monkeypatch.setattr("whatsapp.requests.post", mock_post)
    greeting = client.greeting_message()
    assert "משה לוי" in greeting

def test_client_base_url_format():
    client = WhatsAppClient(instance_id="7107623579", token="abc", agent_name="test")
    assert "7107623579" in client.base_url
