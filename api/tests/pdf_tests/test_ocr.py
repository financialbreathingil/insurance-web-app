"""Tests for OCR module — no real Gemini calls."""
import pytest, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from unittest.mock import patch, MagicMock
from ocr import extract_id_fields, parse_gemini_response


# --- parse_gemini_response ---

def test_parse_full_response():
    raw = """
    first_name: ישראל
    last_name: ישראלי
    id_number: 123456789
    birth_date: 01/01/1990
    gender: זכר
    city: תל אביב
    street: הרצל
    house_number: 5
    """
    result = parse_gemini_response(raw)
    assert result["first_name"] == "ישראל"
    assert result["last_name"] == "ישראלי"
    assert result["id_number"] == "123456789"
    assert result["birth_date"] == "01/01/1990"
    assert result["gender"] == "זכר"
    assert result["city"] == "תל אביב"

def test_parse_missing_field_returns_empty():
    raw = "first_name: ישראל\nlast_name: ישראלי"
    result = parse_gemini_response(raw)
    assert result["id_number"] == ""
    assert result["birth_date"] == ""

def test_parse_strips_whitespace():
    raw = "first_name:   שרה   \nlast_name:  כהן  "
    result = parse_gemini_response(raw)
    assert result["first_name"] == "שרה"
    assert result["last_name"] == "כהן"

def test_parse_gender_normalization_female():
    raw = "first_name: דנה\ngender: נקבה"
    result = parse_gemini_response(raw)
    assert result["gender"] == "נקבה"

def test_parse_returns_all_keys():
    result = parse_gemini_response("")
    expected_keys = {"first_name", "last_name", "id_number", "birth_date", "gender",
                     "city", "street", "house_number"}
    assert expected_keys.issubset(result.keys())


# --- extract_id_fields (mocked Gemini) ---

def test_extract_id_fields_calls_gemini(monkeypatch):
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.text = "first_name: ישראל\nlast_name: ישראלי\nid_number: 123456789\nbirth_date: 01/01/1990\ngender: זכר\ncity: תל אביב\nstreet: הרצל\nhouse_number: 5"
    mock_client.models.generate_content.return_value = mock_response

    with patch("ocr.genai.Client", return_value=mock_client):
        result = extract_id_fields(b"fake_image_bytes", api_key="fake_key")

    assert mock_client.models.generate_content.called
    assert result["first_name"] == "ישראל"
    assert result["id_number"] == "123456789"

def test_extract_id_fields_returns_dict_on_error(monkeypatch):
    with patch("ocr.genai.Client", side_effect=Exception("API error")):
        result = extract_id_fields(b"fake_image_bytes", api_key="fake_key")
    # Should return empty dict, not raise
    assert isinstance(result, dict)
    assert result.get("first_name", "") == ""
