import pytest
from rest_framework.test import APIClient

from accounts.models import Address, User, UserRole

pytestmark = pytest.mark.django_db

REGISTER = "/api/v1/auth/register/"
PASSWORD = "s3cret-Pass-123"


def payload(**overrides):
    return {"username": "neu", "email": "neu@example.com", "password": PASSWORD, **overrides}


def test_register_creates_customer_and_hashes_password(api):
    response = api.post(REGISTER, payload())
    assert response.status_code == 201
    assert "password" not in response.json()
    user = User.objects.get(username="neu")
    assert user.role == UserRole.CUSTOMER
    assert user.password != PASSWORD and user.check_password(PASSWORD)


def test_register_cannot_choose_role_or_staff_flags(api):
    response = api.post(REGISTER, payload(role="admin", is_staff=True, is_superuser=True))
    assert response.status_code == 201
    user = User.objects.get(username="neu")
    assert user.role == UserRole.CUSTOMER
    assert not user.is_staff and not user.is_superuser


def test_register_rejects_duplicate_email_and_weak_password(api, customer):
    assert api.post(REGISTER, payload(email="ANNA@example.com")).status_code == 400
    assert api.post(REGISTER, payload(password="12345678")).status_code == 400


def login(client, identifier="anna", password="s3cret-Pass-123"):
    return client.post("/api/v1/auth/token/", {"username": identifier, "password": password})


def test_login_with_username_and_email(api, customer):
    for identifier in ("anna", "anna@example.com", "Anna@Example.com"):
        response = login(api, identifier)
        assert response.status_code == 200, identifier
        assert response.json()["username"] == "anna"
        assert "rf_access" in response.cookies and "rf_refresh" in response.cookies


def test_login_with_wrong_password_fails(api, customer):
    response = login(api, password="wrong")
    assert response.status_code == 401
    assert "rf_access" not in response.cookies


def test_refresh_with_a_body_token_returns_new_cookies(api, customer):
    refresh = login(api).cookies["rf_refresh"].value
    fresh = APIClient()
    response = fresh.post("/api/v1/auth/token/refresh/", {"refresh": refresh})
    assert response.status_code == 200 and "rf_access" in response.cookies
    assert "access" not in response.json()


def test_refresh_for_deleted_user_is_401_not_500(api, customer):
    refresh = login(api).cookies["rf_refresh"].value
    customer.delete()
    assert APIClient().post("/api/v1/auth/token/refresh/", {"refresh": refresh}).status_code == 401


def test_me_requires_authentication(api):
    assert api.get("/api/v1/auth/me/").status_code == 401


def test_me_returns_profile_and_ignores_role_changes(auth, customer):
    assert auth.get("/api/v1/auth/me/").json()["username"] == "anna"
    response = auth.patch("/api/v1/auth/me/", {"first_name": "Anna", "role": "admin", "username": "root"})
    assert response.status_code == 200
    customer.refresh_from_db()
    assert customer.first_name == "Anna"
    assert customer.role == UserRole.CUSTOMER and customer.username == "anna"


def test_addresses_are_private_to_their_owner(auth, customer, other_customer):
    foreign = Address.objects.create(user=other_customer, street="Fremdweg 1", zip_code="10115", city="Berlin")
    assert auth.get("/api/v1/addresses/").json() == []
    assert auth.get(f"/api/v1/addresses/{foreign.pk}/").status_code == 404
    assert auth.patch(f"/api/v1/addresses/{foreign.pk}/", {"city": "Hamburg"}).status_code == 404
    assert auth.delete(f"/api/v1/addresses/{foreign.pk}/").status_code == 404
    assert Address.objects.filter(pk=foreign.pk).exists()


def test_address_crud_and_single_default(auth, customer):
    first = auth.post("/api/v1/addresses/", {"street": "A 1", "zip_code": "10115", "city": "Berlin", "is_default": True})
    second = auth.post("/api/v1/addresses/", {"street": "B 2", "zip_code": "20095", "city": "Hamburg", "is_default": True})
    assert first.status_code == second.status_code == 201
    assert list(customer.addresses.filter(is_default=True).values_list("street", flat=True)) == ["B 2"]
    assert auth.post("/api/v1/addresses/", {"street": "C", "zip_code": "12", "city": "X"}).status_code == 400


def test_addresses_require_authentication():
    assert APIClient().get("/api/v1/addresses/").status_code == 401
