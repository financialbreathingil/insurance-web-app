"""Tests for scheduler — no real WhatsApp calls."""
import pytest, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from unittest.mock import patch, MagicMock
from session_manager import SessionManager


def _make_stale_session(sm, phone, hours_ago):
    session = sm.get_or_create(phone)
    session.last_activity = time.time() - (hours_ago * 3600)
    sm._save(session)


def test_checkin_sent_for_24h_stale(tmp_path):
    from scheduler import run_checkins
    sm = SessionManager(storage_dir=str(tmp_path))
    _make_stale_session(sm, "972501111111", 25)

    mock_wa = MagicMock()
    mock_wa.checkin_message.return_value = "היי, נשארנו באמצע"

    with patch("scheduler.sm", sm), patch("scheduler.wa", mock_wa):
        run_checkins()

    assert mock_wa.send_text.called
    call_args = mock_wa.send_text.call_args
    assert "972501111111" in call_args[0]


def test_no_checkin_for_active_session(tmp_path):
    from scheduler import run_checkins
    sm = SessionManager(storage_dir=str(tmp_path))
    sm.get_or_create("972502222222")  # recent activity

    mock_wa = MagicMock()
    with patch("scheduler.sm", sm), patch("scheduler.wa", mock_wa):
        run_checkins()

    assert not mock_wa.send_text.called


def test_agent_alert_sent_for_48h_abandoned(tmp_path):
    from scheduler import run_agent_alerts
    sm = SessionManager(storage_dir=str(tmp_path))
    _make_stale_session(sm, "972503333333", 49)

    mock_wa = MagicMock()
    mock_wa.agent_alert_message.return_value = "⚠️ לקוח לא גמר"

    agent_phone = "972509999999"
    with patch("scheduler.sm", sm), \
         patch("scheduler.wa", mock_wa), \
         patch("scheduler.AGENT_PHONE", agent_phone):
        run_agent_alerts()

    assert mock_wa.send_text.called
    call_args = mock_wa.send_text.call_args
    assert agent_phone in call_args[0]


def test_no_alert_for_24h_only(tmp_path):
    from scheduler import run_agent_alerts
    sm = SessionManager(storage_dir=str(tmp_path))
    _make_stale_session(sm, "972504444444", 25)  # only 25h, not 48h

    mock_wa = MagicMock()
    with patch("scheduler.sm", sm), \
         patch("scheduler.wa", mock_wa), \
         patch("scheduler.AGENT_PHONE", "972509999999"):
        run_agent_alerts()

    assert not mock_wa.send_text.called


def test_complete_session_gets_no_checkin(tmp_path):
    from scheduler import run_checkins
    sm = SessionManager(storage_dir=str(tmp_path))
    _make_stale_session(sm, "972505555555", 25)
    sm.mark_complete("972505555555")

    mock_wa = MagicMock()
    with patch("scheduler.sm", sm), patch("scheduler.wa", mock_wa):
        run_checkins()

    assert not mock_wa.send_text.called
