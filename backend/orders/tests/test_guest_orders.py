import uuid

import pytest
from rest_framework.test import APIClient

from accounts.models import User, UserRole
from catalog.models import MenuItem
from orders.models import Order, OrderStatus
from restaurants.models import Restaurant

pytestmark = pytest.mark.django_db

ORDERS = "/api/v1/orders/"
DELIVERY = {"name": "Gast", "email": "gast@example.com", "phone": "030123456", "street": "S 1", "zip_code": "10115", "city": "Berlin"}


def body(**extra):
    dish = MenuItem.objects.get(restaurant__slug="bella-italia", name="Lasagne").pk
    return {"lines": [{"type": "dish", "dish": dish, "quantity": 2}], "delivery": DELIVERY, "payment_method": "card", **extra}


def guest_order(api=None, **extra):
    client = api or APIClient()
    response = client.post(ORDERS, body(**extra), format="json")
    assert response.status_code in (200, 201), response.content
    return response.json()


def url(order, token=None):
    base = f"{ORDERS}{order['id']}/"
    return f"{base}?token={token}" if token else base


def test_guest_can_order_and_receives_a_secret_link_token(api, seeded):
    order = guest_order(api)
    assert order["guest"] is True and len(order["access_token"]) >= 24
    assert Order.objects.get(reference=order["id"]).user is None


def test_guest_reads_exactly_their_order_with_the_token(api, seeded):
    order = guest_order()
    data = APIClient().get(url(order, order["access_token"])).json()
    assert data["id"] == order["id"] and data["total"] == order["total"]
    assert data["access_token"] is None  # der Schlüssel wird nur beim Anlegen ausgegeben


@pytest.mark.parametrize("token", [None, "", "falsch", "x" * 32])
def test_without_the_right_token_the_order_does_not_exist(seeded, token):
    order = guest_order()
    assert APIClient().get(url(order, token)).status_code == 404


def test_a_token_only_opens_its_own_order(seeded):
    first, second = guest_order(), guest_order()
    assert APIClient().get(url(second, first["access_token"])).status_code == 404


def test_guest_token_does_not_open_orders_of_registered_users(auth, seeded):
    mine = auth.post(ORDERS, body(), format="json").json()
    owned = Order.objects.get(reference=mine["id"])
    assert APIClient().get(url(mine, owned.access_token)).status_code == 404


def test_guest_orders_are_not_listed_and_the_list_needs_login(seeded):
    guest_order()
    assert APIClient().get(ORDERS).status_code == 401


def test_guest_orders_are_validated_like_any_other(api, seeded):
    bad = body()
    bad["delivery"] = {**DELIVERY, "zip_code": "12"}
    assert api.post(ORDERS, bad, format="json").status_code == 400
    assert Order.objects.count() == 0


def test_guest_resubmit_with_same_key_returns_the_same_order(seeded):
    key = str(uuid.uuid4())
    first = APIClient().post(ORDERS, body(idempotency_key=key), format="json")
    second = APIClient().post(ORDERS, body(idempotency_key=key), format="json")
    assert (first.status_code, second.status_code) == (201, 200)
    assert first.json()["id"] == second.json()["id"] and Order.objects.count() == 1


def test_guest_orders_are_rate_limited(seeded, monkeypatch):
    from django.core.cache import cache
    from rest_framework.throttling import ScopedRateThrottle

    original = ScopedRateThrottle.THROTTLE_RATES
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {**original, "guest_orders": "2/hour"})
    cache.clear()
    codes = [APIClient().post(ORDERS, body(), format="json").status_code for _ in range(3)]
    cache.clear()
    assert codes == [201, 201, 429]


def test_guest_can_cancel_while_pending(seeded):
    order = guest_order()
    client = APIClient()
    detail = client.get(url(order, order["access_token"])).json()
    assert detail["allowed_next"] == ["cancelled"]
    response = client.post(f"{ORDERS}{order['id']}/status/?token={order['access_token']}", {"status": "cancelled"}, format="json")
    assert response.status_code == 200 and response.json()["status"] == "cancelled"
    assert response.json()["payment"]["status"] == "refunded"


def test_guest_cannot_cancel_without_token_or_after_confirmation(seeded):
    order = guest_order()
    assert APIClient().post(f"{ORDERS}{order['id']}/status/", {"status": "cancelled"}, format="json").status_code == 404
    Order.objects.filter(reference=order["id"]).update(status=OrderStatus.CONFIRMED)
    response = APIClient().post(f"{ORDERS}{order['id']}/status/?token={order['access_token']}", {"status": "cancelled"}, format="json")
    assert response.status_code in (403, 409)
    assert Order.objects.get(reference=order["id"]).status == OrderStatus.CONFIRMED


def test_guest_can_never_confirm_their_own_order(seeded):
    order = guest_order()
    response = APIClient().post(f"{ORDERS}{order['id']}/status/?token={order['access_token']}", {"status": "confirmed"}, format="json")
    assert response.status_code == 403 and Order.objects.get(reference=order["id"]).status == OrderStatus.PENDING


def test_ownerless_restaurant_gives_anonymous_visitors_no_restaurant_rights(seeded):
    """Regression: anonym (pk None) darf nie gleich `owner_id` None des Restaurants sein."""
    Restaurant.objects.filter(slug="bella-italia").update(owner=None)
    order = guest_order()
    other = guest_order()
    response = APIClient().post(f"{ORDERS}{order['id']}/status/?token={other['access_token']}", {"status": "confirmed"}, format="json")
    assert response.status_code == 404 and Order.objects.get(reference=order["id"]).status == OrderStatus.PENDING


def test_restaurant_owner_still_manages_guest_orders(seeded, owner, client_for):
    order = guest_order()
    response = client_for(owner).post(f"{ORDERS}{order['id']}/status/", {"status": "confirmed"}, format="json")
    assert response.status_code == 200
    assert [o["id"] for o in client_for(owner).get(ORDERS).json()] == [order["id"]]


def test_guest_order_can_be_claimed_by_a_new_account(auth, customer, seeded):
    order = guest_order()
    response = auth.post(f"{ORDERS}{order['id']}/claim/?token={order['access_token']}")
    assert response.status_code == 200 and response.json()["guest"] is False
    assert Order.objects.get(reference=order["id"]).user == customer
    assert [o["id"] for o in auth.get(ORDERS).json()] == [order["id"]]
    # Danach ist der Gast-Link wertlos.
    assert APIClient().get(url(order, order["access_token"])).status_code == 404


def test_claim_needs_login_and_the_right_token(auth, seeded):
    order = guest_order()
    assert APIClient().post(f"{ORDERS}{order['id']}/claim/?token={order['access_token']}").status_code == 401
    assert auth.post(f"{ORDERS}{order['id']}/claim/?token=falsch").status_code == 404
    assert auth.post(f"{ORDERS}{order['id']}/claim/").status_code == 404
    assert Order.objects.get(reference=order["id"]).user is None


def test_orders_of_other_users_cannot_be_claimed(auth, seeded, other_customer, client_for):
    theirs = client_for(other_customer).post(ORDERS, body(), format="json").json()
    token = Order.objects.get(reference=theirs["id"]).access_token
    assert auth.post(f"{ORDERS}{theirs['id']}/claim/?token={token}").status_code == 404
    assert Order.objects.get(reference=theirs["id"]).user == other_customer


def test_users_with_restaurant_role_are_not_affected_by_guest_access(seeded):
    boss = User.objects.create_user("boss", "boss@example.com", "s3cret-Pass-123", role=UserRole.RESTAURANT)
    order = guest_order()
    client = APIClient()
    client.force_authenticate(boss)
    assert client.get(url(order)).status_code == 404  # ohne Token und ohne Besitz kein Zugriff
