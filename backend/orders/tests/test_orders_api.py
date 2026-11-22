import uuid
from decimal import Decimal

import pytest

from accounts.models import User, UserRole
from catalog.models import MenuItem
from orders.models import Order, OrderItem, PaymentMethod, PaymentStatus
from orders.services import payments
from restaurants.models import Restaurant

pytestmark = pytest.mark.django_db

ORDERS = "/api/v1/orders/"

DELIVERY = {
    "name": "Anna Beispiel",
    "email": "anna@example.com",
    "phone": "030 123456",
    "street": "Teststraße 1",
    "zip_code": "10115",
    "city": "Berlin",
    "note": "Bitte klingeln",
}


def pk(restaurant: str, name: str) -> int:
    return MenuItem.objects.get(restaurant__slug=restaurant, name=name).pk


def payload(lines=None, **overrides):
    lines = lines or [
        {"type": "dish", "dish": pk("bella-italia", "Pizza Margherita"), "quantity": 2, "options": ["extra-cheese"]},
        {"type": "dish", "dish": pk("bella-italia", "Tiramisù"), "quantity": 1},
    ]
    return {"lines": lines, "delivery": DELIVERY, "payment_method": "card", **overrides}


def place(client, **kwargs):
    return client.post(ORDERS, payload(**kwargs), format="json")


def test_anonymous_orders_become_guest_orders(api, seeded):
    response = api.post(ORDERS, payload(), format="json")
    assert response.status_code == 201
    assert response.json()["guest"] is True and response.json()["access_token"]
    assert Order.objects.get().user is None


def test_order_is_priced_and_stored_server_side(auth, seeded):
    response = place(auth)
    assert response.status_code == 201
    order = response.json()
    assert order["subtotal"] == "31.70" and order["delivery_fee"] == "2.49" and order["total"] == "34.19"
    assert order["status"] == "pending" and order["id"].startswith("RF-")
    assert order["restaurant"] == "bella-italia" and order["restaurant_name"] == "Bella Italia"
    assert [i["name"] for i in order["items"]] == ["Pizza Margherita", "Tiramisù"]
    assert order["items"][0]["options"] == [{"id": "extra-cheese", "group": "Extras", "name": "Extra Käse", "price": "1.50"}]
    assert order["payment"] == {"method": "card", "status": "paid", "amount": "34.19"}
    assert [h["status"] for h in order["history"]] == ["pending"]
    assert order["delivery"]["city"] == "Berlin"


def test_tampered_prices_in_the_request_change_nothing(auth, seeded):
    lines = [{**line, "unit_price": "0.01", "line_total": "0.01"} for line in payload()["lines"]]
    order = place(auth, lines=lines, total="0.01", subtotal="0.01", delivery_fee="0").json()
    assert order["total"] == "34.19"


def test_menu_order_keeps_components_snapshot(auth, seeded):
    ids = [pk("bella-italia", n) for n in ("Caprese", "Lasagne", "Panna Cotta")]
    order = place(auth, lines=[{"type": "menu", "dishes": ids, "quantity": 1}]).json()
    item = order["items"][0]
    assert item["kind"] == "menu" and item["unit_price"] == "28.90"
    assert [c["name"] for c in item["components"]] == ["Caprese", "Lasagne", "Panna Cotta"]


def test_order_is_a_snapshot_later_catalog_changes_do_not_affect_it(auth, seeded):
    ref = place(auth).json()["id"]
    MenuItem.objects.filter(name="Pizza Margherita").update(price=Decimal("99.00"), name="Umbenannt")
    Restaurant.objects.filter(slug="bella-italia").update(name="Neuer Name", delivery_fee=Decimal("9.99"))
    order = auth.get(f"{ORDERS}{ref}/").json()
    assert order["total"] == "34.19" and order["items"][0]["name"] == "Pizza Margherita"
    assert order["restaurant_name"] == "Bella Italia" and order["items"][0]["unit_price"] == "12.40"


def test_minimum_order_value_is_enforced(auth, seeded):
    small = [{"type": "dish", "dish": pk("bella-italia", "Gelato (3 Kugeln)")}]
    response = place(auth, lines=small)
    assert response.status_code == 400 and "Mindestbestellwert" in str(response.json())
    assert Order.objects.count() == 0


def test_unavailable_dish_blocks_the_order(auth, seeded):
    lines = [{"type": "dish", "dish": pk("bella-italia", "Saltimbocca alla Romana"), "quantity": 2}]
    response = place(auth, lines=lines)
    assert response.status_code == 409 and response.json()["unavailable"] == ["Saltimbocca alla Romana"]
    assert Order.objects.count() == 0


def test_dish_becoming_unavailable_between_quote_and_order(auth, seeded):
    body = payload()
    MenuItem.objects.filter(pk=body["lines"][1]["dish"]).update(is_available=False)
    assert place(auth).status_code == 409


def test_single_restaurant_rule(auth, seeded):
    lines = [
        {"type": "dish", "dish": pk("bella-italia", "Lasagne"), "quantity": 2},
        {"type": "dish", "dish": pk("wok-and-roll", "Pad Thai")},
    ]
    assert place(auth, lines=lines).status_code == 400


@pytest.mark.parametrize(
    "delivery",
    [
        {**DELIVERY, "zip_code": "123"},
        {**DELIVERY, "phone": "12"},
        {**DELIVERY, "email": "kein-email"},
        {**DELIVERY, "name": ""},
    ],
)
def test_delivery_details_are_validated(auth, seeded, delivery):
    assert place(auth, delivery=delivery).status_code == 400
    assert Order.objects.count() == 0


def test_invalid_payment_method(auth, seeded):
    assert place(auth, payment_method="bitcoin").status_code == 400


def test_cash_is_pending_until_delivery_then_paid(auth, seeded, owner, client_for):
    ref = place(auth, payment_method="cash").json()["id"]
    assert Order.objects.get(reference=ref).payment.status == PaymentStatus.PENDING
    boss = client_for(owner)
    for target in ("confirmed", "preparing", "ready", "on_the_way", "delivered"):
        assert boss.post(f"{ORDERS}{ref}/status/", {"status": target}, format="json").status_code == 200
    assert Order.objects.get(reference=ref).payment.status == PaymentStatus.PAID


def test_failed_payment_creates_no_order(auth, seeded, monkeypatch):
    class Declining:
        def charge(self, **kwargs):
            raise payments.PaymentFailed("Zahlung abgelehnt.")

    monkeypatch.setattr("orders.views.get_gateway", lambda: Declining())
    response = place(auth)
    assert response.status_code == 402 and "abgelehnt" in response.json()["detail"]
    # Alles wurde zurückgerollt: keine halbe Bestellung.
    assert Order.objects.count() == 0 and OrderItem.objects.count() == 0


def test_repeated_submit_with_same_key_creates_one_order(auth, seeded):
    key = str(uuid.uuid4())
    first = place(auth, idempotency_key=key)
    second = place(auth, idempotency_key=key)
    assert first.status_code == 201 and second.status_code == 200
    assert first.json()["id"] == second.json()["id"]
    assert Order.objects.count() == 1


def test_same_key_from_different_users_is_independent(auth, seeded, other_customer, client_for):
    key = str(uuid.uuid4())
    place(auth, idempotency_key=key)
    assert place(client_for(other_customer), idempotency_key=key).status_code == 201
    assert Order.objects.count() == 2


def test_customers_only_see_their_own_orders(auth, seeded, other_customer, client_for):
    mine = place(auth).json()["id"]
    theirs = place(client_for(other_customer)).json()["id"]
    assert [o["id"] for o in auth.get(ORDERS).json()] == [mine]
    assert auth.get(f"{ORDERS}{theirs}/").status_code == 404
    assert auth.post(f"{ORDERS}{theirs}/status/", {"status": "cancelled"}, format="json").status_code == 404
    assert Order.objects.get(reference=theirs).status == "pending"


def test_order_list_requires_authentication_and_detail_needs_a_key(api, seeded):
    assert api.get(ORDERS).status_code == 401
    assert api.get(f"{ORDERS}RF-ABCDEFGH/").status_code == 404


def test_restaurant_users_see_only_orders_of_their_restaurants(seeded, owner, customer, client_for):
    own = place(client_for(customer)).json()["id"]
    wok = [{"type": "dish", "dish": pk("wok-and-roll", "Pad Thai"), "quantity": 2}]
    other = place(client_for(customer), lines=wok).json()["id"]
    boss = client_for(owner)
    assert [o["id"] for o in boss.get(ORDERS).json()] == [own]
    assert boss.get(f"{ORDERS}{own}/").status_code == 200
    assert boss.get(f"{ORDERS}{other}/").status_code == 404


def test_admin_sees_all_orders(seeded, customer, other_customer, client_for):
    admin = User.objects.create_user("chef", "chef@example.com", "s3cret-Pass-123", role=UserRole.ADMIN)
    place(client_for(customer))
    place(client_for(other_customer))
    assert len(client_for(admin).get(ORDERS).json()) == 2


def set_status(client, ref, target):
    return client.post(f"{ORDERS}{ref}/status/", {"status": target}, format="json")


def test_customer_can_cancel_while_pending_and_payment_is_refunded(auth, seeded):
    ref = place(auth).json()["id"]
    assert auth.get(f"{ORDERS}{ref}/").json()["allowed_next"] == ["cancelled"]
    response = set_status(auth, ref, "cancelled")
    assert response.status_code == 200 and response.json()["status"] == "cancelled"
    assert response.json()["payment"]["status"] == PaymentStatus.REFUNDED
    assert [h["status"] for h in response.json()["history"]] == ["pending", "cancelled"]


def test_cash_order_cancellation_voids_the_payment(auth, seeded):
    ref = place(auth, payment_method=PaymentMethod.CASH).json()["id"]
    assert set_status(auth, ref, "cancelled").json()["payment"]["status"] == PaymentStatus.VOID


def test_customer_cannot_confirm_or_cancel_after_confirmation(auth, seeded, owner, client_for):
    ref = place(auth).json()["id"]
    assert set_status(auth, ref, "confirmed").status_code == 403  # darf nur das Restaurant
    assert set_status(client_for(owner), ref, "confirmed").status_code == 200
    assert auth.get(f"{ORDERS}{ref}/").json()["allowed_next"] == []
    assert set_status(auth, ref, "cancelled").status_code == 403
    assert Order.objects.get(reference=ref).status == "confirmed"


def test_restaurant_walks_the_full_workflow(auth, seeded, owner, client_for):
    ref = place(auth).json()["id"]
    boss = client_for(owner)
    for target in ("confirmed", "preparing", "ready", "on_the_way", "delivered"):
        assert set_status(boss, ref, target).json()["status"] == target
    final = auth.get(f"{ORDERS}{ref}/").json()
    assert [h["status"] for h in final["history"]] == ["pending", "confirmed", "preparing", "ready", "on_the_way", "delivered"]
    assert set_status(boss, ref, "cancelled").status_code == 409  # Endzustand


def test_invalid_jumps_are_rejected(auth, seeded, owner, client_for):
    ref = place(auth).json()["id"]
    boss = client_for(owner)
    assert set_status(boss, ref, "delivered").status_code == 409
    assert set_status(boss, ref, "pending").status_code == 409
    assert set_status(boss, ref, "nonsense").status_code == 400
    assert Order.objects.get(reference=ref).status == "pending"


def test_cancel_not_possible_once_on_the_way(auth, seeded, owner, client_for):
    ref = place(auth).json()["id"]
    boss = client_for(owner)
    for target in ("confirmed", "preparing", "ready", "on_the_way"):
        set_status(boss, ref, target)
    assert set_status(boss, ref, "cancelled").status_code == 409


def test_foreign_restaurant_owner_cannot_touch_the_order(auth, seeded, client_for):
    ref = place(auth).json()["id"]
    wok_owner = User.objects.create_user("wok-owner", "wok@example.com", "s3cret-Pass-123", role=UserRole.RESTAURANT)
    Restaurant.objects.filter(slug="wok-and-roll").update(owner=wok_owner)
    assert set_status(client_for(wok_owner), ref, "confirmed").status_code == 404


def test_customer_role_cannot_gain_restaurant_rights_by_owning_nothing(auth, seeded):
    ref = place(auth).json()["id"]
    for target in ("confirmed", "preparing", "delivered"):
        assert set_status(auth, ref, target).status_code in (403, 409)
    assert Order.objects.get(reference=ref).status == "pending"
