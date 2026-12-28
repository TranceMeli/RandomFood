"""Performance auf Datenbankebene: Die Zahl der Abfragen darf nicht mit der Datenmenge wachsen (kein N+1)."""

import uuid

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from catalog.models import MenuItem

pytestmark = pytest.mark.django_db

API = "/api/v1/"


def count_queries(client, url, **params) -> int:
    with CaptureQueriesContext(connection) as ctx:
        response = client.get(API + url, params)
    assert response.status_code == 200, response.content
    return len(ctx)


def test_restaurant_list_uses_the_same_queries_for_one_or_many_restaurants(api, seeded):
    one = count_queries(api, "restaurants/", cuisine="italian")
    many = count_queries(api, "restaurants/")
    assert one == many


def test_menu_item_list_uses_the_same_queries_for_one_or_many_restaurants(api, seeded):
    one = count_queries(api, "menu-items/", restaurant="bella-italia")
    many = count_queries(api, "menu-items/")
    assert one == many


def test_list_endpoints_stay_within_a_small_query_budget(api, seeded):
    for url in ["restaurants/", "menu-items/", "cuisines/", "allergens/"]:
        assert count_queries(api, url) <= 8, url


def place_order(client, quantity=2):
    dish = MenuItem.objects.get(restaurant__slug="bella-italia", name="Pizza Margherita").pk
    body = {
        "lines": [{"type": "dish", "dish": dish, "quantity": quantity}],
        "delivery": {"name": "Anna", "email": "anna@example.com", "phone": "030 123456", "street": "Teststraße 1", "zip_code": "10115", "city": "Berlin"},
        "payment_method": "cash",
        "idempotency_key": str(uuid.uuid4()),
    }
    assert client.post(API + "orders/", body, format="json").status_code == 201


def test_order_list_does_not_query_per_order(auth, seeded):
    place_order(auth)
    one = count_queries(auth, "orders/")
    for _ in range(4):
        place_order(auth)
    many = count_queries(auth, "orders/")
    assert one == many


def test_menu_generation_stays_within_a_small_query_budget(api, seeded):
    body = {"settings": {"cuisine": None, "diet": "all", "course_count": 4, "max_budget": "60", "excluded_allergens": [], "excluded_dishes": []}, "menu": None}
    with CaptureQueriesContext(connection) as ctx:
        response = api.post(API + "menu-generator/generate/", body, format="json")
    assert response.status_code == 200
    assert len(ctx) <= 15
