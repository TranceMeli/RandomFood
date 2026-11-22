from datetime import datetime, timedelta, timezone as dt_timezone
from zoneinfo import ZoneInfo

import pytest

from catalog.models import MenuItem
from orders.models import Order
from restaurants.models import OpeningHours, Restaurant
from restaurants.services import opening_status

pytestmark = pytest.mark.django_db

BERLIN = ZoneInfo("Europe/Berlin")
QUOTE = "/api/v1/cart/quote/"
ORDERS = "/api/v1/orders/"
DELIVERY = {"name": "A", "email": "a@example.com", "phone": "030123456", "street": "S 1", "zip_code": "10115", "city": "Berlin"}

# 2026-11-18 ist ein Mittwoch.
WED_NOON = datetime(2026, 11, 18, 12, 0, tzinfo=BERLIN)
WED_2300 = datetime(2026, 11, 18, 23, 0, tzinfo=BERLIN)
SAT_2330 = datetime(2026, 11, 21, 23, 30, tzinfo=BERLIN)
MON_NOON = datetime(2026, 11, 16, 12, 0, tzinfo=BERLIN)


def lasagne(quantity=2):
    return [{"type": "dish", "dish": MenuItem.objects.get(restaurant__slug="bella-italia", name="Lasagne").pk, "quantity": quantity}]


def place(client, **extra):
    return client.post(ORDERS, {"lines": lasagne(), "delivery": DELIVERY, "payment_method": "card", **extra}, format="json")


def iso(dt: datetime) -> str:
    return dt.astimezone(dt_timezone.utc).isoformat()


def bella():
    return Restaurant.objects.prefetch_related("opening_hours").get(slug="bella-italia")


def test_open_status_shows_closing_time(seeded):
    assert opening_status(bella(), WED_NOON) == {"is_open": True, "open_until": "22:00", "next_open": None}


def test_closed_status_names_the_next_opening(seeded):
    assert opening_status(bella(), WED_2300) == {"is_open": False, "open_until": None, "next_open": "Morgen ab 11:00"}
    assert opening_status(bella(), datetime(2026, 11, 18, 8, 0, tzinfo=BERLIN))["next_open"] == "Heute ab 11:00"
    assert opening_status(bella(), SAT_2330)["next_open"] == "Morgen ab 12:00"  # Sonntag öffnet später


def test_rest_day_is_skipped(seeded):
    linde = Restaurant.objects.prefetch_related("opening_hours").get(slug="zur-linde")
    assert opening_status(linde, MON_NOON)["next_open"] == "Morgen ab 11:30"  # Montag ist Ruhetag


def test_closing_time_itself_counts_as_closed(seeded):
    assert opening_status(bella(), datetime(2026, 11, 18, 22, 0, tzinfo=BERLIN))["is_open"] is False
    assert opening_status(bella(), datetime(2026, 11, 18, 21, 59, tzinfo=BERLIN))["is_open"] is True


def test_utc_input_is_converted_to_local_time(seeded):
    assert opening_status(bella(), WED_NOON.astimezone(dt_timezone.utc))["is_open"] is True


def test_restaurant_without_hours_is_unknown_and_orderable(api, seeded, clock):
    OpeningHours.objects.filter(restaurant__slug="bella-italia").delete()
    clock(WED_2300)
    assert opening_status(bella())["is_open"] is None
    assert api.post(QUOTE, {"lines": lasagne()}, format="json").json()["issues"] == []


def test_public_api_exposes_status_and_phone(api, seeded, clock):
    data = api.get("/api/v1/restaurants/bella-italia/").json()
    assert data["status"] == {"is_open": True, "open_until": "22:00", "next_open": None}
    assert data["phone"].startswith("030")
    clock(WED_2300)
    assert api.get("/api/v1/restaurants/bella-italia/").json()["status"]["next_open"] == "Morgen ab 11:00"


def test_quote_reports_closed_restaurant_without_failing(api, seeded, clock):
    clock(WED_2300)
    data = api.post(QUOTE, {"lines": lasagne()}, format="json").json()
    assert data["is_open"] is False and data["next_open"] == "Morgen ab 11:00"
    assert any("geschlossen" in issue for issue in data["issues"])


def test_order_is_rejected_while_closed_without_schedule(auth, seeded, clock):
    clock(WED_2300)
    response = place(auth)
    assert response.status_code == 400 and "geschlossen" in str(response.json())
    assert Order.objects.count() == 0


def test_closed_restaurant_accepts_a_scheduled_order_for_opening_hours(auth, seeded, clock):
    clock(WED_2300)
    when = datetime(2026, 11, 19, 13, 0, tzinfo=BERLIN)  # Donnerstag 13:00
    response = place(auth, scheduled_for=iso(when))
    assert response.status_code == 201, response.content
    created = response.json()
    assert datetime.fromisoformat(created["scheduled_for"]) == when
    assert datetime.fromisoformat(created["estimated_arrival"]) == when


def test_schedule_while_open_is_allowed_too(auth, seeded):
    when = WED_NOON + timedelta(hours=3)
    assert place(auth, scheduled_for=iso(when)).status_code == 201


@pytest.mark.parametrize(
    "offset, message",
    [
        (timedelta(minutes=10), "mindestens"),  # zu kurzfristig (Vorlauf = Lieferzeit, mind. 20 Minuten)
        (timedelta(days=8), "7 Tage"),
        (timedelta(hours=12), "geschlossen"),  # Mittwoch 24:00 → Donnerstag 00:00, Restaurant geschlossen
    ],
)
def test_invalid_schedules_are_rejected(auth, seeded, offset, message):
    response = place(auth, scheduled_for=iso(WED_NOON + offset))
    assert response.status_code == 400 and message in str(response.json())
    assert Order.objects.count() == 0


def test_estimated_arrival_without_schedule_uses_the_restaurants_eta(auth, seeded):
    created = place(auth).json()
    arrival = datetime.fromisoformat(created["estimated_arrival"])
    placed = datetime.fromisoformat(created["created_at"])
    assert arrival - placed == timedelta(minutes=40)  # Bella Italia: 25–40 Minuten
    assert created["scheduled_for"] is None
    assert created["restaurant_phone"].startswith("030")


def test_quote_reports_a_schedule_error_without_failing(api, seeded, clock):
    clock(WED_NOON)
    too_soon = api.post(QUOTE, {"lines": lasagne(), "scheduled_for": iso(WED_NOON + timedelta(minutes=5))}, format="json").json()
    assert "mindestens" in too_soon["schedule_error"]
    fine = api.post(QUOTE, {"lines": lasagne(), "scheduled_for": iso(WED_NOON + timedelta(hours=2))}, format="json").json()
    assert fine["schedule_error"] is None and fine["issues"] == []
