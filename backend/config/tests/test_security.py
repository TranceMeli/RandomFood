"""Sicherheitstests quer über alle Endpunkte: Anmeldung, Rollen, Tokens, Fehlerbehandlung und Eingaben."""

from datetime import timedelta

import pytest
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from accounts.models import User, UserRole

pytestmark = pytest.mark.django_db

API = "/api/v1/"

# Endpunkte, die ohne Anmeldung nicht erreichbar sein dürfen (Lesezugriff).
LOGIN_REQUIRED = [
    "auth/me/",
    "addresses/",
    "saved-menus/",
    "favorites/",
    "orders/",
    "manage/restaurants/",
    "manage/menu-items/",
    "manage/stats/",
    "manage/users/",
    "manage/cuisines/",
    "manage/categories/",
]
ADMIN_ONLY = ["manage/users/", "manage/cuisines/", "manage/categories/"]
STAFF = ["manage/restaurants/", "manage/menu-items/", "manage/stats/"]
PUBLIC = ["health/", "cuisines/", "allergens/", "restaurants/", "menu-items/", "menu-generator/suggestions/"]


@pytest.fixture
def admin_user(db):
    return User.objects.create_user("root", "root@example.com", "s3cret-Pass-123", role=UserRole.ADMIN)


def status_for(client, path):
    return client.get(API + path).status_code


@pytest.mark.parametrize("path", LOGIN_REQUIRED)
def test_anonymous_users_get_401_on_protected_endpoints(api, seeded, path):
    assert status_for(api, path) == 401


@pytest.mark.parametrize("path", PUBLIC)
def test_public_endpoints_work_without_login(api, seeded, path):
    assert status_for(api, path) == 200


@pytest.mark.parametrize("path", ["manage/restaurants/", "manage/menu-items/", "manage/stats/", "manage/users/", "manage/cuisines/", "manage/categories/"])
def test_customers_get_403_on_management_endpoints(client_for, customer, seeded, path):
    assert status_for(client_for(customer), path) == 403


@pytest.mark.parametrize("path", ADMIN_ONLY)
def test_restaurant_owners_cannot_use_admin_endpoints(client_for, owner, path):
    assert status_for(client_for(owner), path) == 403


@pytest.mark.parametrize("path", STAFF)
def test_restaurant_owners_can_use_their_own_management_endpoints(client_for, owner, path):
    assert status_for(client_for(owner), path) == 200


@pytest.mark.parametrize("path", ADMIN_ONLY + STAFF)
def test_admins_can_use_every_management_endpoint(client_for, admin_user, seeded, path):
    assert status_for(client_for(admin_user), path) == 200


def test_owners_cannot_create_or_delete_restaurants(client_for, owner):
    client = client_for(owner)
    assert client.post(API + "manage/restaurants/", {"name": "Neu"}, format="json").status_code == 403
    assert client.delete(API + "manage/restaurants/bella-italia/").status_code == 403


def test_customers_cannot_change_their_role_through_any_profile_endpoint(auth, customer):
    auth.patch(API + "auth/me/", {"role": "admin", "is_staff": True, "is_superuser": True}, format="json")
    customer.refresh_from_db()
    assert customer.role == UserRole.CUSTOMER and not customer.is_staff and not customer.is_superuser


# --- Tokens -------------------------------------------------------------------------------------


def bearer(client, token):
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def test_garbage_and_tampered_tokens_are_rejected(api, customer):
    token = str(AccessToken.for_user(customer))
    head, payload, signature = token.split(".")
    tampered = f"{head}.{payload}.{signature[:-3]}abc"
    for bad in ["nonsense", tampered, ""]:
        assert bearer(api, bad).get(API + "auth/me/").status_code == 401


def test_expired_access_tokens_are_rejected(api, customer):
    token = AccessToken.for_user(customer)
    token.set_exp(lifetime=-timedelta(minutes=1))
    assert bearer(api, str(token)).get(API + "auth/me/").status_code == 401


def test_refresh_tokens_cannot_be_used_as_access_tokens(api, customer):
    refresh = str(RefreshToken.for_user(customer))
    assert bearer(api, refresh).get(API + "auth/me/").status_code == 401


def test_tokens_of_deactivated_users_stop_working(api, customer):
    token = str(AccessToken.for_user(customer))
    User.objects.filter(pk=customer.pk).update(is_active=False)
    assert bearer(api, token).get(API + "auth/me/").status_code == 401


# --- Fehlerbehandlung ---------------------------------------------------------------------------


def test_login_errors_do_not_reveal_whether_an_account_exists(api, customer):
    unknown = api.post(API + "auth/token/", {"username": "niemand", "password": "x"}, format="json")
    wrong = api.post(API + "auth/token/", {"username": "anna", "password": "falsch"}, format="json")
    assert unknown.status_code == wrong.status_code == 401
    assert unknown.json() == wrong.json()


def test_errors_are_json_without_internal_details(api, seeded, settings):
    settings.DEBUG = False
    for response in [api.get(API + "gibt-es-nicht/"), api.get(API + "restaurants/gibt-es-nicht/"), api.post(API + "cart/quote/", "{kaputt", content_type="application/json")]:
        assert response["Content-Type"].startswith("application/json") or response.status_code == 404
        body = response.content.decode()
        assert "Traceback" not in body and "site-packages" not in body and "settings.py" not in body


def test_passwords_never_appear_in_responses(api, customer):
    for response in [api.post(API + "auth/token/", {"username": "anna", "password": "s3cret-Pass-123"}, format="json"), api.post(API + "auth/register/", {"username": "neu", "email": "neu@example.com", "password": "s3cret-Pass-123"}, format="json")]:
        assert "s3cret-Pass-123" not in response.content.decode()
        assert "password" not in response.json() or response.status_code >= 400
