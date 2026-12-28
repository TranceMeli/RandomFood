from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from accounts.models import User


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup, django_db_blocker):
    """Demo-Daten einmal pro Testlauf einspielen. Jeder Test läuft danach in einer Transaktion,
    die zurückgerollt wird; die Stammdaten bleiben also unverändert für alle Tests erhalten."""
    with django_db_blocker.unblock():
        call_command("seed_demo", verbosity=0)


@pytest.fixture
def seeded(db):
    """Marker-Fixture: Die Demo-Daten sind bereits vorhanden (siehe django_db_setup)."""


@pytest.fixture
def customer(db):
    return User.objects.create_user("anna", "anna@example.com", "s3cret-Pass-123")


@pytest.fixture
def other_customer(db):
    return User.objects.create_user("ben", "ben@example.com", "s3cret-Pass-123")


@pytest.fixture
def auth(api, customer):
    """Angemeldeter API-Client (Kunde „anna“)."""
    # Die Tokens stehen nur in Cookies; API-Clients dürfen sie als Bearer-Header schicken.
    response = api.post("/api/v1/auth/token/", {"username": "anna", "password": "s3cret-Pass-123"})
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {response.cookies['rf_access'].value}")
    return api


@pytest.fixture
def client_for():
    """Erzeugt einen API-Client, der als der übergebene Benutzer angemeldet ist."""

    def make(user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    return make


@pytest.fixture
def owner(db, seeded):
    """Restaurant-Benutzer, dem „Bella Italia“ gehört."""
    from accounts.models import UserRole
    from restaurants.models import Restaurant

    user = User.objects.create_user("bella-owner", "owner@example.com", "s3cret-Pass-123", role=UserRole.RESTAURANT)
    Restaurant.objects.filter(slug="bella-italia").update(owner=user)
    return user


BERLIN = ZoneInfo("Europe/Berlin")
OPEN_WEDNESDAY_NOON = datetime(2026, 11, 18, 12, 0, tzinfo=BERLIN)


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    """Alle Tests laufen standardmäßig am Mittwoch, 18.11.2026 um 12:00 Uhr (alle Demo-Restaurants geöffnet).

    Einzelne Tests ändern die Uhr über `clock(datetime(...))`.
    """
    state = {"now": OPEN_WEDNESDAY_NOON}
    monkeypatch.setattr("restaurants.services.current_time", lambda: state["now"])

    def set_time(value: datetime) -> None:
        state["now"] = value

    return set_time


@pytest.fixture(autouse=True)
def clean_throttle_cache():
    """Rate-Limits liegen im Cache; ohne Leeren würden sie sich über alle Tests aufsummieren."""
    from django.core.cache import cache

    cache.clear()
    yield
    cache.clear()
