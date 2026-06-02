"""Tests for session manager — pure Python, no external calls."""
import pytest, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from session_manager import SessionManager, Session, SessionStatus


def test_create_new_session(tmp_path):
    sm = SessionManager(storage_dir=str(tmp_path))
    session = sm.get_or_create("972501234567")
    assert session.phone == "972501234567"
    assert session.status == SessionStatus.ACTIVE

def test_session_persists(tmp_path):
    sm = SessionManager(storage_dir=str(tmp_path))
    sm.get_or_create("972501234567")
    sm2 = SessionManager(storage_dir=str(tmp_path))
    session = sm2.get_or_create("972501234567")
    assert session.phone == "972501234567"

def test_save_answer(tmp_path):
    sm = SessionManager(storage_dir=str(tmp_path))
    sm.get_or_create("972501234567")
    sm.save_answer("972501234567", "first_name", "ישראל")
    session = sm.get_or_create("972501234567")
    assert session.answers.get("first_name") == "ישראל"

def test_session_status_complete(tmp_path):
    sm = SessionManager(storage_dir=str(tmp_path))
    sm.get_or_create("972501234567")
    sm.mark_complete("972501234567")
    session = sm.get_or_create("972501234567")
    assert session.status == SessionStatus.COMPLETE

def test_get_stale_sessions_24h(tmp_path):
    sm = SessionManager(storage_dir=str(tmp_path))
    session = sm.get_or_create("972501234567")
    # Manually set last_activity to 25 hours ago
    session.last_activity = time.time() - (25 * 3600)
    sm._save(session)
    stale = sm.get_stale_sessions(hours=24)
    assert any(s.phone == "972501234567" for s in stale)

def test_get_abandoned_sessions_48h(tmp_path):
    sm = SessionManager(storage_dir=str(tmp_path))
    session = sm.get_or_create("972501234567")
    session.last_activity = time.time() - (49 * 3600)
    sm._save(session)
    abandoned = sm.get_abandoned_sessions(hours=48)
    assert any(s.phone == "972501234567" for s in abandoned)

def test_active_session_not_stale(tmp_path):
    sm = SessionManager(storage_dir=str(tmp_path))
    sm.get_or_create("972501234567")
    stale = sm.get_stale_sessions(hours=24)
    assert not any(s.phone == "972501234567" for s in stale)

def test_complete_session_not_in_stale(tmp_path):
    sm = SessionManager(storage_dir=str(tmp_path))
    session = sm.get_or_create("972501234567")
    session.last_activity = time.time() - (25 * 3600)
    sm._save(session)
    sm.mark_complete("972501234567")
    stale = sm.get_stale_sessions(hours=24)
    assert not any(s.phone == "972501234567" for s in stale)

def test_update_last_activity(tmp_path):
    sm = SessionManager(storage_dir=str(tmp_path))
    session = sm.get_or_create("972501234567")
    old_time = session.last_activity
    time.sleep(0.01)
    sm.touch("972501234567")
    updated = sm.get_or_create("972501234567")
    assert updated.last_activity > old_time
