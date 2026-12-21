import uuid

import pytest
from fastapi.testclient import TestClient

from database import SessionLocal, User
from main import app

client = TestClient(app)


def _unique_email(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}@example.com"


def _promote_to_admin(email: str) -> None:
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        if user is None:
            raise AssertionError(f"Përdoruesi {email} nuk u gjet")
        user.role = "admin"
        db.commit()
    finally:
        db.close()


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_list_properties():
    response = client.get("/api/properties", params={"page": 1, "page_size": 5})
    assert response.status_code == 200
    body = response.json()
    assert "items" in body
    assert "total" in body


def test_predict():
    response = client.post(
        "/api/predict",
        json={
            "location": "Prishtinë",
            "bedrooms": 2,
            "bathrooms": 1,
            "area_sqm": 70,
            "property_type": "Apartment",
        },
    )
    assert response.status_code == 200
    assert response.json()["predicted_price"] > 0


def test_crud_flow_with_roles():
    user_email = _unique_email("user")
    admin_email = _unique_email("admin")

    assert client.post(
        "/api/auth/register",
        json={"email": user_email, "password": "secret12", "role": "user"},
    ).status_code == 201

    assert client.post(
        "/api/auth/register",
        json={"email": admin_email, "password": "secret12", "role": "admin"},
    ).status_code == 201
    # Vetëm ADMIN_EMAIL merr rol admin në regjistrim; testi e promovon përdoruesin e testit.
    _promote_to_admin(admin_email)

    user_token = client.post(
        "/api/auth/login",
        json={"email": user_email, "password": "secret12"},
    ).json()["access_token"]

    admin_token = client.post(
        "/api/auth/login",
        json={"email": admin_email, "password": "secret12"},
    ).json()["access_token"]

    headers_user = {"Authorization": f"Bearer {user_token}"}
    headers_admin = {"Authorization": f"Bearer {admin_token}"}

    create = client.post(
        "/api/properties",
        headers=headers_user,
        json={
            "title": "Pytest Property",
            "location": "Ferizaj",
            "price": 88000,
            "bedrooms": 3,
            "bathrooms": 1,
            "area_sqm": 90,
            "property_type": "House",
        },
    )
    assert create.status_code == 201
    prop_id = create.json()["id"]

    get_one = client.get(f"/api/properties/{prop_id}")
    assert get_one.status_code == 200

    update = client.put(
        f"/api/properties/{prop_id}",
        headers=headers_user,
        json={
            "title": "Pytest Updated",
            "location": "Ferizaj",
            "price": 90000,
            "bedrooms": 3,
            "bathrooms": 2,
            "area_sqm": 90,
            "property_type": "House",
        },
    )
    assert update.status_code == 200
    assert update.json()["title"] == "Pytest Updated"

    other_email = _unique_email("other")
    client.post(
        "/api/auth/register",
        json={"email": other_email, "password": "secret12", "role": "user"},
    )
    other_token = client.post(
        "/api/auth/login",
        json={"email": other_email, "password": "secret12"},
    ).json()["access_token"]
    forbidden_update = client.put(
        f"/api/properties/{prop_id}",
        headers={"Authorization": f"Bearer {other_token}"},
        json={
            "title": "Hack",
            "location": "Ferizaj",
            "price": 90000,
            "bedrooms": 3,
            "bathrooms": 2,
            "area_sqm": 90,
            "property_type": "House",
        },
    )
    assert forbidden_update.status_code == 403

    forbidden_delete = client.delete(f"/api/properties/{prop_id}", headers=headers_user)
    assert forbidden_delete.status_code == 403

    ok_delete = client.delete(f"/api/properties/{prop_id}", headers=headers_admin)
    assert ok_delete.status_code == 204

    missing = client.get(f"/api/properties/{prop_id}")
    assert missing.status_code == 404
