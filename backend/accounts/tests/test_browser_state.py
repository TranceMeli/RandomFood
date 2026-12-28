"""Browser-Zustand in der Session statt im localStorage."""

import pytest
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db

URL = "/api/v1/session/state/"
CSRF = "/api/v1/auth/csrf/"


def browser() -> tuple[APIClient, dict]:
    client = APIClient(enforce_csrf_checks=True)
    token = client.get(CSRF).json()["csrfToken"]
    return client, {"HTTP_X_CSRFTOKEN": token}


def test_starts_empty_for_guests():
    assert APIClient().get(URL).json() == {}


def test_state_roundtrip_and_partial_update():
    client, csrf = browser()
    line = {"key": "a", "restaurantId": "1", "kind": "dish", "dishId": "2", "quantity": 1, "optionIds": []}
    assert client.put(URL, {"cart": [line]}, format="json", **csrf).status_code == 200
    client.put(URL, {"address": {"street": "Weg 1", "zip": "10115", "city": "Berlin"}}, format="json", **csrf)
    state = client.get(URL).json()
    assert state["cart"] == [line] and state["address"]["city"] == "Berlin"  # zweites PUT ersetzt nur die Adresse


def test_state_is_isolated_per_browser():
    first, csrf = browser()
    first.put(URL, {"favorites": ["7"]}, format="json", **csrf)
    assert APIClient().get(URL).json() == {}


def test_put_requires_csrf_token():
    client, _ = browser()
    assert client.put(URL, {"favorites": ["1"]}, format="json").status_code == 403


@pytest.mark.parametrize(
    "payload",
    [
        {"cart": [{"k": 1}] * 51},
        {"cart": [{"note": "x" * 25_000}]},
        {"cart": "kein Array"},
        {"favorites": ["x" * 41]},
        {"favorites": ["1"] * 201},
        {"address": {"street": "x" * 201, "zip": "1", "city": "B"}},
        {"guestOrders": {str(i): "t" for i in range(11)}},
    ],
)
def test_rejects_oversized_or_malformed_state(payload):
    client, csrf = browser()
    assert client.put(URL, payload, format="json", **csrf).status_code == 400


def test_session_cookie_is_http_only():
    client, csrf = browser()
    response = client.put(URL, {"favorites": ["1"]}, format="json", **csrf)
    assert response.cookies["sessionid"]["httponly"]
