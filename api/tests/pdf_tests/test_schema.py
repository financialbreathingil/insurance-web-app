"""Tests for data schema validation."""
import pytest
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from schema import ClientData, EmployerData, InvestmentData, AccountData, validate_client


def test_valid_client():
    client = ClientData(
        first_name="ישראל", last_name="ישראלי",
        id_number="123456789", birth_date="01/01/1985",
        gender="זכר", marital_status="נשוי",
        street="הרצל", house_number="10", city="תל אביב",
        postal_code="6123456", mobile="0501234567", email="a@b.com",
        employment_status="שכיר"
    )
    assert client.first_name == "ישראל"
    assert client.id_number == "123456789"

def test_id_must_be_9_digits():
    with pytest.raises(ValueError):
        ClientData(
            first_name="א", last_name="ב", id_number="12345",  # too short
            birth_date="01/01/1985", gender="זכר", marital_status="נשוי",
            street="א", house_number="1", city="ת\"א",
            postal_code="123456", mobile="0501234567", email="a@b.com",
            employment_status="שכיר"
        )

def test_mobile_format():
    with pytest.raises(ValueError):
        ClientData(
            first_name="א", last_name="ב", id_number="123456789",
            birth_date="01/01/1985", gender="זכר", marital_status="נשוי",
            street="א", house_number="1", city="ת\"א",
            postal_code="123456", mobile="abc",  # invalid
            email="a@b.com", employment_status="שכיר"
        )

def test_gender_valid_values():
    with pytest.raises(ValueError):
        ClientData(
            first_name="א", last_name="ב", id_number="123456789",
            birth_date="01/01/1985", gender="אחר",  # invalid
            marital_status="נשוי", street="א", house_number="1",
            city="ת\"א", postal_code="123456", mobile="0501234567",
            email="a@b.com", employment_status="שכיר"
        )

def test_validate_client_returns_missing_fields():
    data = {"first_name": "ישראל"}  # missing many fields
    missing = validate_client(data)
    assert "last_name" in missing
    assert "id_number" in missing
    assert "mobile" in missing

def test_investment_track_code_valid():
    inv = InvestmentData(track_code="456", management_fee_percent=0.5)
    assert inv.track_code == "456"

def test_investment_track_code_invalid():
    with pytest.raises(ValueError):
        InvestmentData(track_code="9999", management_fee_percent=0.5)  # not a real track

def test_management_fee_range():
    with pytest.raises(ValueError):
        InvestmentData(track_code="456", management_fee_percent=5.0)  # too high
