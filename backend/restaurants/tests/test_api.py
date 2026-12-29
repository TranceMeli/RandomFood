from datetime import time

import pytest

from restaurants.models import OpeningHours, Restaurant
from restaurants.services import group_opening_hours

pytestmark = pytest.mark.django_db


def test_group_opening_hours_merges_consecutive_equal_days():
    r = Restaurant(name="X", slug="x")
    rows = [
        OpeningHours(restaurant=r, weekday=d, opens=time(11), closes=time(22)) for d in range(0, 4)
    ] + [
        OpeningHours(restaurant=r, weekday=4, opens=time(11), closes=time(23)),
        OpeningHours(restaurant=r, weekday=5, opens=time(11), closes=time(23)),
        OpeningHours(restaurant=r, weekday=6),
    ]
    assert group_opening_hours(rows) == [
        {"days": "Mo – Do", "time": "11:00 – 22:00"},
        {"days": "Fr – Sa", "time": "11:00 – 23:00"},
        {"days": "So", "time": "Ruhetag"},
    ]


def test_seed_is_idempotent(seeded):
    from django.core.management import call_command

    from catalog.models import MenuItem

    before = (Restaurant.objects.count(), MenuItem.objects.count())
    call_command("seed_demo", verbosity=0)
    assert (Restaurant.objects.count(), MenuItem.objects.count()) == before == (7, 125)


def test_restaurant_list_is_public_and_sorted_by_rating(api, seeded):
    response = api.get("/api/v1/restaurants/")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 7
    assert [r["rating"] for r in data] == sorted((r["rating"] for r in data), reverse=True)
    first = data[0]
    assert first["id"] == "olive-garden-kitchen"
    assert set(first["cuisine_ids"]) == {"mediterranean", "greek", "oriental"}
    assert first["delivery_fee"] == "0.00"  # Geld bleibt ein String, kein Float


def test_restaurant_filters(api, seeded):
    assert [r["id"] for r in api.get("/api/v1/restaurants/?cuisine=italian").json()] == ["bella-italia"]
    assert [r["id"] for r in api.get("/api/v1/restaurants/?q=ramen").json()] == ["wok-and-roll"]
    fees = [float(r["delivery_fee"]) for r in api.get("/api/v1/restaurants/?ordering=fee").json()]
    assert fees == sorted(fees)
    assert api.get("/api/v1/restaurants/?q=gibtesnicht").json() == []


def test_restaurant_detail_by_slug_and_inactive_hidden(api, seeded):
    detail = api.get("/api/v1/restaurants/zur-linde/").json()
    assert detail["hours"][0] == {"days": "Mo", "time": "Ruhetag"}
    Restaurant.objects.filter(slug="zur-linde").update(is_active=False)
    assert api.get("/api/v1/restaurants/zur-linde/").status_code == 404
    assert api.get("/api/v1/menu-items/?restaurant=zur-linde").json() == []


def test_restaurants_are_read_only_for_everyone(api, auth, seeded):
    assert api.post("/api/v1/restaurants/", {"name": "Hack"}).status_code == 405
    assert api.delete("/api/v1/restaurants/bella-italia/").status_code == 405


def test_list_uses_constant_number_of_queries(api, seeded, django_assert_max_num_queries):
    with django_assert_max_num_queries(6):
        api.get("/api/v1/restaurants/")


def test_restaurants_expose_coordinates_for_the_map(api, seeded):
    rows = api.get("/api/v1/restaurants/").json()
    rows = rows["results"] if isinstance(rows, dict) else rows
    assert rows and all(isinstance(r["latitude"], float) and isinstance(r["longitude"], float) for r in rows)
    assert all(52.3 < r["latitude"] < 52.7 and 13.1 < r["longitude"] < 13.7 for r in rows)  # Berlin


def test_restaurant_without_coordinates_is_still_listed(api, seeded):
    Restaurant.objects.filter(slug="bella-italia").update(latitude=None, longitude=None)
    rows = api.get("/api/v1/restaurants/").json()
    rows = rows["results"] if isinstance(rows, dict) else rows
    bella = next(r for r in rows if r["id"] == "bella-italia")
    assert bella["latitude"] is None and bella["longitude"] is None
