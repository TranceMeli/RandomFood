"""Anmeldung über httpOnly-Cookies: Flags, CSRF-Schutz, Erneuern und Abmelden."""

import pytest
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db

API = "/api/v1/"
CREDENTIALS = {"username": "anna", "password": "s3cret-Pass-123"}


def browser() -> APIClient:
    """Ein Client, der wie ein Browser CSRF-Prüfungen erzwingt und Cookies behält."""
    return APIClient(enforce_csrf_checks=True)


def login(client):
    response = client.post(API + "auth/token/", CREDENTIALS)
    assert response.status_code == 200, response.content
    return response


def csrf_headers(client) -> dict:
    token = client.get(API + "auth/csrf/").json()["csrfToken"]
    return {"HTTP_X_CSRFTOKEN": token}


# --- Cookies ------------------------------------------------------------------------------------


def test_login_sets_httponly_cookies_and_returns_no_token_in_the_body(customer):
    response = login(browser())
    for name in ("rf_access", "rf_refresh"):
        cookie = response.cookies[name]
        assert cookie["httponly"], name
        assert cookie["samesite"] == "Lax", name
        assert cookie.value not in response.content.decode()
    body = response.json()
    assert "access" not in body and "refresh" not in body
    assert body["username"] == "anna"


def test_cookies_are_limited_to_the_paths_that_need_them(customer):
    response = login(browser())
    assert response.cookies["rf_access"]["path"] == "/api/"
    assert response.cookies["rf_refresh"]["path"] == "/api/v1/auth/"


def test_session_hint_cookie_is_readable_by_scripts_but_holds_no_secret(customer):
    hint = login(browser()).cookies["rf_session"]
    assert not hint["httponly"]
    assert hint.value == "1"


def test_cookies_are_secure_outside_debug_mode(customer, settings):
    settings.AUTH_COOKIE_SECURE = True
    response = login(browser())
    assert all(response.cookies[name]["secure"] for name in ("rf_access", "rf_refresh", "rf_session"))


def test_cookie_access_tokens_expire_with_the_token(customer):
    response = login(browser())
    assert int(response.cookies["rf_access"]["max-age"]) == 30 * 60
    assert int(response.cookies["rf_refresh"]["max-age"]) == 7 * 24 * 3600


# --- Anmeldung mit Cookie ------------------------------------------------------------------------


def test_cookie_authenticates_requests(customer):
    client = browser()
    login(client)
    assert client.get(API + "auth/me/").json()["username"] == "anna"


def test_invalid_cookie_means_anonymous_not_an_error_on_public_endpoints(seeded):
    client = APIClient()
    client.cookies["rf_access"] = "kaputt"
    assert client.get(API + "restaurants/").status_code == 200
    assert client.get(API + "auth/me/").status_code == 401


def test_bearer_header_still_works_without_csrf_token(customer):
    token = login(APIClient()).cookies["rf_access"].value
    client = browser()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    assert client.patch(API + "auth/me/", {"first_name": "Anna"}, format="json").status_code == 200


# --- CSRF ---------------------------------------------------------------------------------------


def test_changing_requests_with_a_cookie_need_a_csrf_token(customer):
    client = browser()
    login(client)
    assert client.patch(API + "auth/me/", {"first_name": "Anna"}, format="json").status_code == 403
    assert client.patch(API + "auth/me/", {"first_name": "Anna"}, format="json", **csrf_headers(client)).status_code == 200


def test_reading_requests_do_not_need_a_csrf_token(customer):
    client = browser()
    login(client)
    assert client.get(API + "addresses/").status_code == 200


def test_csrf_token_from_a_foreign_origin_is_rejected(customer):
    client = browser()
    login(client)
    response = client.patch(API + "auth/me/", {"first_name": "X"}, format="json", HTTP_ORIGIN="https://evil.example", **csrf_headers(client))
    assert response.status_code == 403


def test_trusted_origin_with_csrf_token_is_accepted(customer, settings):
    settings.CSRF_TRUSTED_ORIGINS = ["http://localhost:5173"]
    client = browser()
    login(client)
    response = client.patch(API + "auth/me/", {"first_name": "X"}, format="json", HTTP_ORIGIN="http://localhost:5173", **csrf_headers(client))
    assert response.status_code == 200


def test_csrf_endpoint_returns_a_token_and_sets_the_cookie(db):
    response = APIClient().get(API + "auth/csrf/")
    assert response.status_code == 200
    assert response.json()["csrfToken"] and "csrftoken" in response.cookies


# --- Erneuern -----------------------------------------------------------------------------------


def test_refresh_uses_the_cookie_and_rotates_both_tokens(customer):
    client = browser()
    old = login(client).cookies["rf_refresh"].value
    response = client.post(API + "auth/token/refresh/", {}, **csrf_headers(client))
    assert response.status_code == 200
    assert response.cookies["rf_refresh"].value != old
    assert client.get(API + "auth/me/").status_code == 200


def test_refresh_with_a_cookie_needs_a_csrf_token(customer):
    client = browser()
    login(client)
    assert client.post(API + "auth/token/refresh/", {}).status_code == 403


def test_a_used_refresh_token_cannot_be_used_again(customer):
    client = browser()
    old = login(client).cookies["rf_refresh"].value
    assert client.post(API + "auth/token/refresh/", {}, **csrf_headers(client)).status_code == 200
    assert APIClient().post(API + "auth/token/refresh/", {"refresh": old}).status_code == 401


def test_refresh_without_any_token_is_401(db):
    assert APIClient().post(API + "auth/token/refresh/", {}).status_code == 401


# --- Abmelden -----------------------------------------------------------------------------------


def test_logout_clears_the_cookies_and_blocks_the_refresh_token(customer):
    client = browser()
    refresh = login(client).cookies["rf_refresh"].value
    response = client.post(API + "auth/logout/", {}, **csrf_headers(client))
    assert response.status_code == 204
    for name in ("rf_access", "rf_refresh", "rf_session"):
        assert response.cookies[name].value == "" and int(response.cookies[name]["max-age"]) == 0
    assert APIClient().post(API + "auth/token/refresh/", {"refresh": refresh}).status_code == 401


def test_logout_with_a_cookie_needs_a_csrf_token(customer):
    client = browser()
    login(client)
    assert client.post(API + "auth/logout/", {}).status_code == 403


def test_logout_without_session_is_harmless(db):
    assert APIClient().post(API + "auth/logout/", {}).status_code == 204


# --- Missbrauchsschutz --------------------------------------------------------------------------


def test_login_attempts_are_rate_limited(customer):
    client = APIClient()
    codes = [client.post(API + "auth/token/", {"username": "anna", "password": "falsch"}).status_code for _ in range(11)]
    assert codes[:10] == [401] * 10 and codes[10] == 429
