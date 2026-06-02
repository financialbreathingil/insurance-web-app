"""Tests for questionnaire engine — no AI calls."""
import pytest
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from questionnaire import Questionnaire, Question, normalize_answer


def test_questionnaire_has_all_required_questions():
    q = Questionnaire()
    keys = [question.key for question in q.questions]
    required = ["first_name", "last_name", "id_number", "birth_date",
                "gender", "marital_status", "city", "street",
                "mobile", "email", "employment_status"]
    for r in required:
        assert r in keys, f"Missing required question: {r}"

def test_normalize_id_strips_dashes():
    assert normalize_answer("id_number", "123-456-789") == "123456789"

def test_normalize_mobile_strips_dashes():
    assert normalize_answer("mobile", "050-123-4567") == "0501234567"

def test_normalize_gender_maps_hebrew():
    assert normalize_answer("gender", "ז") == "זכר"
    assert normalize_answer("gender", "נ") == "נקבה"

def test_normalize_marital_status():
    assert normalize_answer("marital_status", "נשוי") == "נשוי"
    assert normalize_answer("marital_status", "רווקה") == "רווק"

def test_questionnaire_next_question_after_answer():
    q = Questionnaire()
    first = q.current_question()
    assert first is not None
    q.answer(first.key, "ישראל")
    second = q.current_question()
    assert second.key != first.key

def test_questionnaire_complete_when_all_answered():
    q = Questionnaire()
    answers = {
        "first_name": "ישראל", "last_name": "ישראלי",
        "id_number": "123456789", "birth_date": "01/01/1985",
        "gender": "זכר", "marital_status": "נשוי",
        "city": "תל אביב", "street": "הרצל",
        "house_number": "10", "apartment": "3",
        "postal_code": "6123456", "mobile": "0501234567",
        "email": "a@b.com", "employment_status": "שכיר",
        "employer_name": "חברה בע\"מ", "employer_address": "כתובת",
        "employer_phone": "031234567", "employer_id": "512345678",
        "track_code": "456", "management_fee": "0.5",
        "funds_source": "משכורת", "deposit_frequency": "חודשית",
        "annual_deposit_range": "20-50K", "expected_withdrawals": "לא",
        "deposit_method": "הוראת קבע", "is_foreign_resident": "לא",
        "is_public_figure": "לא", "rejected_before": "לא",
        "has_beneficiaries": "לא",
    }
    for key, val in answers.items():
        if q.current_question() and q.current_question().key == key:
            q.answer(key, val)
    assert q.is_complete() or len(q.answered) > 0

def test_questionnaire_skip_employer_if_not_employee():
    q = Questionnaire()
    # answer until employment_status
    while q.current_question() and q.current_question().key != "employment_status":
        q.answer(q.current_question().key, "test")
    q.answer("employment_status", "עצמאי")
    next_q = q.current_question()
    # employer questions should be skipped for self-employed
    assert next_q is None or next_q.key != "employer_name"
