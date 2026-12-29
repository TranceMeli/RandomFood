"""Probleme melden und Erstattungen: Rechte, Fristen, Beträge."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User, UserRole
from catalog.models import MenuItem
from orders.models import Order, OrderStatus, OrderStatusEvent, PaymentStatus

pytestmark = pytest.mark.django_db

ORDERS = "/api/v1/orders/"
DELIVERY = {"name": "Anna", "email": "anna@example.com", "phone": "030123456", "street": "S 1", "zip_code": "10115", "city": "Berlin"}


def place(client, **extra):
    dish = MenuItem.objects.get(restaurant__slug="bella-italia", name="Lasagne").pk
    body = {"lines": [{"type": "dish", "dish": dish, "quantity": 2}], "delivery": DELIVERY, "payment_method": "card", **extra}
    response = client.post(ORDERS, body, format="json")
    assert response.status_code == 201, response.content
    return response.json()


def deliver(order, *, when=None):
    """Setzt die Bestellung auf „zugestellt“, ohne den ganzen Ablauf durchzuspielen."""
    row = Order.objects.get(reference=order["id"])
    row.status = OrderStatus.DELIVERED
    row.save()
    event = OrderStatusEvent.objects.create(order=row, status=OrderStatus.DELIVERED)
    if when:
        OrderStatusEvent.objects.filter(pk=event.pk).update(created_at=when)
    return row


def report(client, order, token=None, **body):
    url = f"{ORDERS}{order['id']}/issue/" + (f"?token={token}" if token else "")
    return client.post(url, {"reason": "missing_item", **body}, format="json")


def resolve(client, order, **body):
    return client.post(f"{ORDERS}{order['id']}/issue/resolve/", body, format="json")


@pytest.fixture
def delivered(auth, seeded):
    order = place(auth)
    deliver(order)
    return order


def test_customer_reports_a_problem_with_a_delivered_order(auth, delivered):
    item = delivered["items"][0]["id"]
    response = report(auth, delivered, items=[item], message="Eine Lasagne fehlt")
    assert response.status_code == 201
    issue = response.json()["issue"]
    assert issue["status"] == "open" and issue["items"] == [item]
    assert Decimal(issue["suggested_refund"]) == Decimal(delivered["items"][0]["line_total"])
    assert response.json()["can_report_issue"] is False


def test_order_detail_tells_whether_a_problem_can_be_reported(auth, seeded, delivered):
    assert auth.get(f"{ORDERS}{delivered['id']}/").json()["can_report_issue"] is True
    fresh = place(auth)
    assert auth.get(f"{ORDERS}{fresh['id']}/").json()["can_report_issue"] is False


def test_cannot_report_before_delivery(auth, seeded):
    order = place(auth)
    assert report(auth, order).status_code == 409


def test_cannot_report_twice(auth, delivered):
    assert report(auth, delivered).status_code == 201
    assert report(auth, delivered).status_code == 409


def test_cannot_report_after_the_deadline(auth, seeded):
    order = place(auth)
    deliver(order, when=timezone.now() - timedelta(days=8))
    assert report(auth, order).status_code == 409


def test_items_must_belong_to_the_order(auth, seeded):
    first, second = place(auth), place(auth)
    deliver(first), deliver(second)
    foreign = second["items"][0]["id"]
    assert report(auth, first, items=[foreign]).status_code == 409


def test_invalid_reason_is_rejected(auth, delivered):
    assert report(auth, delivered, reason="egal").status_code == 400


def test_other_customers_cannot_see_or_report(delivered, other_customer, client_for):
    stranger = client_for(other_customer)
    assert report(stranger, delivered).status_code == 404


def test_guest_reports_with_token_only(api, seeded):
    order = place(api)
    deliver(order)
    assert report(APIClient(), order).status_code == 404
    assert report(APIClient(), order, token="falsch").status_code == 404
    response = report(APIClient(), order, token=order["access_token"])
    assert response.status_code == 201


def test_restaurant_refunds_the_reported_items(auth, delivered, owner, client_for):
    item = delivered["items"][0]
    report(auth, delivered, items=[item["id"]])
    response = resolve(client_for(owner), delivered, decision="approve", note="Tut uns leid")
    assert response.status_code == 200
    issue = response.json()["issue"]
    assert issue["status"] == "approved" and Decimal(issue["refund_amount"]) == Decimal(item["line_total"])
    assert response.json()["can_resolve_issue"] is False


def test_full_refund_marks_the_payment_as_refunded(auth, delivered, owner, client_for):
    report(auth, delivered)
    resolve(client_for(owner), delivered, decision="approve", refund_amount=delivered["total"])
    assert Order.objects.get(reference=delivered["id"]).payment.status == PaymentStatus.REFUNDED


def test_partial_refund_keeps_the_payment_paid(auth, delivered, owner, client_for):
    report(auth, delivered)
    resolve(client_for(owner), delivered, decision="approve", refund_amount="1.00")
    assert Order.objects.get(reference=delivered["id"]).payment.status == PaymentStatus.PAID


def test_refund_cannot_exceed_the_order_value_or_be_zero(auth, delivered, owner, client_for):
    report(auth, delivered)
    boss = client_for(owner)
    assert resolve(boss, delivered, decision="approve", refund_amount="9999").status_code == 409
    assert resolve(boss, delivered, decision="approve", refund_amount="0").status_code == 409
    assert resolve(boss, delivered, decision="approve").status_code == 409  # keine Artikel gewählt: kein Vorschlag


def test_restaurant_can_reject_with_a_reason(auth, delivered, owner, client_for):
    report(auth, delivered, reason="late")
    response = resolve(client_for(owner), delivered, decision="reject", note="Lieferzeit wurde eingehalten")
    issue = response.json()["issue"]
    assert issue["status"] == "rejected" and Decimal(issue["refund_amount"]) == 0
    assert issue["resolution_note"] == "Lieferzeit wurde eingehalten"


def test_decision_is_final(auth, delivered, owner, client_for):
    report(auth, delivered, items=[delivered["items"][0]["id"]])
    boss = client_for(owner)
    assert resolve(boss, delivered, decision="reject").status_code == 200
    assert resolve(boss, delivered, decision="approve").status_code == 409


def test_customer_cannot_decide_on_their_own_report(auth, delivered):
    report(auth, delivered, items=[delivered["items"][0]["id"]])
    assert resolve(auth, delivered, decision="approve").status_code == 403


def test_restaurant_of_another_order_cannot_decide(auth, delivered, client_for):
    report(auth, delivered)
    other = User.objects.create_user("other-boss", "o@example.com", "s3cret-Pass-123", role=UserRole.RESTAURANT)
    assert resolve(client_for(other), delivered, decision="reject").status_code == 404


def test_admin_can_decide(auth, delivered, client_for):
    report(auth, delivered)
    admin = User.objects.create_user("boss", "a@example.com", "s3cret-Pass-123", role=UserRole.ADMIN)
    assert resolve(client_for(admin), delivered, decision="reject").status_code == 200


def test_resolve_without_a_report_is_404(auth, delivered, owner, client_for):
    assert resolve(client_for(owner), delivered, decision="reject").status_code == 404


def test_staff_sees_open_report_and_may_resolve(auth, delivered, owner, client_for):
    report(auth, delivered)
    detail = client_for(owner).get(f"{ORDERS}{delivered['id']}/").json()
    assert detail["issue"]["status"] == "open" and detail["can_resolve_issue"] is True
    assert auth.get(f"{ORDERS}{delivered['id']}/").json()["can_resolve_issue"] is False


def test_message_length_is_limited(auth, delivered):
    assert report(auth, delivered, message="x" * 501).status_code == 400


def test_restaurant_cannot_report_on_behalf_of_the_customer(auth, delivered, owner, client_for):
    boss = client_for(owner)
    assert report(boss, delivered).status_code == 403
    assert boss.get(f"{ORDERS}{delivered['id']}/").json()["can_report_issue"] is False
