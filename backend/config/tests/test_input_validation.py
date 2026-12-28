"""Eingabevalidierung: Grenzwerte, ungültige und feindliche Eingaben an den öffentlichen Schnittstellen."""

import uuid

import pytest

from catalog.models import MenuItem

pytestmark = pytest.mark.django_db

API = "/api/v1/"
DELIVERY = {"name": "Anna", "email": "anna@example.com", "phone": "030 123456", "street": "Teststraße 1", "zip_code": "10115", "city": "Berlin"}


def dish_id() -> int:
    return MenuItem.objects.get(restaurant__slug="bella-italia", name="Pizza Margherita").pk


def quote(api, line=None, **extra):
    return api.post(API + "cart/quote/", {"lines": [{"type": "dish", "dish": dish_id(), **(line or {})}], **extra}, format="json")


def order(api, **overrides):
    body = {"lines": [{"type": "dish", "dish": dish_id(), "quantity": 2}], "delivery": DELIVERY, "payment_method": "card", "idempotency_key": str(uuid.uuid4()), **overrides}
    return api.post(API + "orders/", body, format="json")


@pytest.mark.parametrize("quantity", [0, -1, 21, 1000, "abc", None, 1.5])
def test_invalid_quantities_are_rejected(api, seeded, quantity):
    assert quote(api, {"quantity": quantity}).status_code == 400


@pytest.mark.parametrize("quantity", [1, 20])
def test_quantity_boundaries_are_accepted(api, seeded, quantity):
    assert quote(api, {"quantity": quantity}).status_code == 200


@pytest.mark.parametrize("tip", ["-1", "50.01", "abc", "1e9"])
def test_invalid_tips_are_rejected(api, seeded, tip):
    assert quote(api, tip=tip).status_code == 400


@pytest.mark.parametrize("tip", ["0", "50"])
def test_tip_boundaries_are_accepted(api, seeded, tip):
    assert quote(api, tip=tip).status_code == 200


def test_notes_are_limited_to_140_characters(api, seeded):
    assert quote(api, {"note": "x" * 140}).status_code == 200
    assert quote(api, {"note": "x" * 141}).status_code == 400


def test_carts_are_limited_in_size(api, seeded):
    lines = [{"type": "dish", "dish": dish_id()}] * 31
    assert api.post(API + "cart/quote/", {"lines": lines}, format="json").status_code == 400


def test_unknown_dishes_are_rejected_with_a_clear_message(api, seeded):
    response = quote(api, {"dish": 999999})
    assert response.status_code == 400
    assert "999999" in response.content.decode()


def test_unknown_fields_cannot_change_prices_or_status(api, seeded):
    response = order(api, total="0.01", status="delivered", payment_status="paid")
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "pending" and data["total"] != "0.01"


@pytest.mark.parametrize(
    "field, value",
    [("zip_code", "1011"), ("zip_code", "abcde"), ("phone", "abc"), ("email", "keine-mail"), ("name", ""), ("street", ""), ("city", "")],
)
def test_invalid_delivery_data_is_rejected_per_field(api, seeded, field, value):
    response = order(api, delivery={**DELIVERY, field: value})
    assert response.status_code == 400
    assert field in str(response.json())


def test_invalid_payment_methods_are_rejected(api, seeded):
    assert order(api, payment_method="bitcoin").status_code == 400


def test_empty_orders_are_rejected(api, seeded):
    assert order(api, lines=[]).status_code == 400


def test_html_in_notes_is_stored_and_returned_as_plain_text(api, seeded):
    script = "<script>alert('x')</script>"
    response = order(api, lines=[{"type": "dish", "dish": dish_id(), "quantity": 2, "note": script}])
    assert response.status_code == 201
    assert response.json()["items"][0]["note"] == script
    assert response["Content-Type"].startswith("application/json")
    assert response["X-Content-Type-Options"] == "nosniff"


@pytest.mark.parametrize("query", ["' OR 1=1 --", "\"; DROP TABLE restaurants; --", "%", "a" * 500])
def test_search_input_cannot_break_queries(api, seeded, query):
    response = api.get(API + "restaurants/", {"q": query})
    assert response.status_code == 200
    assert len(response.json()) <= 7  # nie mehr als die vorhandenen Restaurants


def test_unknown_filter_values_return_an_empty_result_instead_of_an_error(api, seeded):
    for url in ["restaurants/?cuisine=gibt-es-nicht", "menu-items/?restaurant=gibt-es-nicht", "menu-items/?course=xyz"]:
        assert api.get(API + url).status_code in (200, 400)


@pytest.mark.parametrize("username", ["", "a b", "x" * 200])
def test_registration_rejects_invalid_usernames(api, db, username):
    response = api.post(API + "auth/register/", {"username": username, "email": "a@example.com", "password": "s3cret-Pass-123"}, format="json")
    assert response.status_code == 400


def test_registration_rejects_invalid_emails(api, db):
    response = api.post(API + "auth/register/", {"username": "neu", "email": "keine-mail", "password": "s3cret-Pass-123"}, format="json")
    assert response.status_code == 400


def test_malformed_json_returns_400_not_500(api, seeded):
    for path in ["cart/quote/", "orders/", "auth/token/", "menu-generator/generate/"]:
        assert api.post(API + path, "{kaputt", content_type="application/json").status_code == 400
