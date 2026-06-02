"""Tests for PDF filler — no AI calls."""
import pytest
import os, sys, fitz
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from pdf_filler import fill_hazdamut, fill_kyc, fill_b2

SAMPLE_DATA = {
    "client": {
        "first_name": "ישראל", "last_name": "ישראלי",
        "id_number": "123456789", "birth_date": "01/01/1985",
        "gender": "זכר", "marital_status": "נשוי",
        "address": {"street": "הרצל", "house_number": "10",
                    "apartment": "3", "city": "תל אביב", "postal_code": "6123456"},
        "mobile": "0501234567", "email": "a@b.com",
        "employment_status": "שכיר",
        "is_foreign_resident": False, "is_public_figure": False
    },
    "employer": {"name": "חברה בעמ", "address": "ויצמן 5", "phone": "031234567", "id": "512345678"},
    "investment": {"track_name": "כלל השתלמות כללי", "track_code": "456", "management_fee_percent": "0.5"},
    "account": {"purpose": "חיסכון לטווח ארוך", "deposit_frequency": "חודשית",
                "annual_deposit_range": "20-50K", "funds_source": "משכורת",
                "deposit_method": "הוראת קבע", "expected_withdrawals": False},
    "kyc": {"rejected_before": False}
}

SAMPLE_AGENT = {
    "first_name": "איתי", "last_name": "קלר",
    "license_number": "12345", "company_agent_number": "67890",
    "agency_name": "סוכנות קלר", "phone": "054-9999999", "email": "itai@keller.com"
}


def _get_widget_values(path: str) -> dict:
    """Return {field_name: field_value} for all non-empty text widgets in a PDF."""
    doc = fitz.open(path)
    values = {}
    for page in doc:
        for w in page.widgets():
            if w.field_type_string in ("Text", "ComboBox") and w.field_value:
                values[w.field_name] = str(w.field_value)
    doc.close()
    return values


def _get_all_text(path: str) -> str:
    """Extract all visible text from a PDF (static + widget content streams)."""
    doc = fitz.open(path)
    text = "".join(page.get_text() for page in doc)
    # Also include widget field values (some forms don't embed them in content stream)
    for page in doc:
        for w in page.widgets():
            if w.field_value and isinstance(w.field_value, str):
                text += w.field_value
    doc.close()
    return text


def test_fill_hazdamut_creates_file(tmp_path):
    out = str(tmp_path / "hazdamut.pdf")
    fill_hazdamut(SAMPLE_DATA, SAMPLE_AGENT, out)
    assert os.path.exists(out)
    assert os.path.getsize(out) > 100_000  # PDF must be non-trivial size


def test_fill_hazdamut_contains_client_name(tmp_path):
    out = str(tmp_path / "hazdamut.pdf")
    fill_hazdamut(SAMPLE_DATA, SAMPLE_AGENT, out)
    widgets = _get_widget_values(out)
    assert widgets.get("FirstName") == "ישראל", f"FirstName widget = {widgets.get('FirstName')!r}"
    assert widgets.get("LastName") == "ישראלי", f"LastName widget = {widgets.get('LastName')!r}"


def test_fill_hazdamut_contains_id_number(tmp_path):
    out = str(tmp_path / "hazdamut.pdf")
    fill_hazdamut(SAMPLE_DATA, SAMPLE_AGENT, out)
    widgets = _get_widget_values(out)
    assert widgets.get("PID") == "123456789", f"PID widget = {widgets.get('PID')!r}"


def test_fill_kyc_creates_file(tmp_path):
    out = str(tmp_path / "kyc.pdf")
    fill_kyc(SAMPLE_DATA, SAMPLE_AGENT, out)
    assert os.path.exists(out)
    assert os.path.getsize(out) > 50_000


def test_fill_b2_creates_file(tmp_path):
    out = str(tmp_path / "b2.pdf")
    fill_b2(SAMPLE_DATA, SAMPLE_AGENT, out)
    assert os.path.exists(out)


def test_fill_b2_contains_agent_name(tmp_path):
    out = str(tmp_path / "b2.pdf")
    fill_b2(SAMPLE_DATA, SAMPLE_AGENT, out)
    widgets = _get_widget_values(out)
    agent_full = "איתי קלר"
    # AgentName on page 2, SuchnutnTypeName on page 1
    assert (widgets.get("AgentName") == agent_full or
            widgets.get("SuchnutnTypeName") == agent_full), \
        f"Agent name not found in widgets: {widgets}"


def test_all_forms_use_same_client_data(tmp_path):
    """All 3 forms should contain consistent client ID (in widgets or text)."""
    for name, fn in [("h.pdf", fill_hazdamut), ("k.pdf", fill_kyc), ("b.pdf", fill_b2)]:
        out = str(tmp_path / name)
        fn(SAMPLE_DATA, SAMPLE_AGENT, out)
        # Check widget values first, fall back to text extraction
        widgets = _get_widget_values(out)
        pid_in_widgets = any("123456789" in str(v) for v in widgets.values())
        text = _get_all_text(out)
        pid_in_text = "123456789" in text
        assert pid_in_widgets or pid_in_text, f"{name} missing ID number (widgets={widgets.get('PID')})"
