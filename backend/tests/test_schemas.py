import pytest
from pydantic import ValidationError

from schemas import PredictRequest, PropertyCreate, UserCreate


def test_property_create_rejects_negative_price():
    with pytest.raises(ValidationError):
        PropertyCreate(
            title="Test",
            location="Prishtinë",
            price=-1,
            bedrooms=2,
            bathrooms=1,
            area_sqm=50,
            property_type="Apartment",
        )


def test_property_create_rejects_zero_area():
    with pytest.raises(ValidationError):
        PropertyCreate(
            title="Test",
            location="Prishtinë",
            price=50000,
            bedrooms=2,
            bathrooms=1,
            area_sqm=0,
            property_type="Apartment",
        )


def test_user_create_short_password():
    with pytest.raises(ValidationError):
        UserCreate(email="a@b.com", password="123")


def test_predict_request_valid():
    payload = PredictRequest(
        location="Pejë",
        bedrooms=1,
        bathrooms=1,
        area_sqm=40,
        property_type="Apartment",
    )
    assert payload.area_sqm == 40.0
