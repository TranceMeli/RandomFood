"""Bestellstatus: erlaubte Übergänge und Rechte pro Rolle."""

from accounts.models import UserRole
from orders.models import Order, OrderStatus, OrderStatusEvent, PaymentMethod, PaymentStatus

S = OrderStatus

# Normaler Ablauf; Stornierung ist bis „Bereit zur Lieferung“ möglich, danach nicht mehr.
TRANSITIONS: dict[str, set[str]] = {
    S.PENDING: {S.CONFIRMED, S.CANCELLED},
    S.CONFIRMED: {S.PREPARING, S.CANCELLED},
    S.PREPARING: {S.READY, S.CANCELLED},
    S.READY: {S.ON_THE_WAY, S.CANCELLED},
    S.ON_THE_WAY: {S.DELIVERED},
    S.DELIVERED: set(),
    S.CANCELLED: set(),
}


class TransitionNotAllowed(Exception):
    """Der Statuswechsel ist für diese Rolle oder von diesem Status aus nicht erlaubt (HTTP 409)."""


def allowed_transitions(user, order: Order, *, guest: bool = False) -> set[str]:
    """Zielstatus, die `user` für `order` setzen darf.

    `guest=True` bedeutet: Der Zugriff erfolgt über den geheimen Bestell-Link einer Gast-Bestellung.
    """
    base = TRANSITIONS[order.status]
    if not user.is_authenticated:
        # Anonym (nie Restaurant oder Admin): nur Gäste mit gültigem Link, nur Stornierung vor der Bestätigung.
        if guest and order.user_id is None:
            return {S.CANCELLED} if order.status == S.PENDING else set()
        return set()
    if user.is_superuser or getattr(user, "role", None) == UserRole.ADMIN:
        return set(base)
    if order.restaurant.owner_id is not None and order.restaurant.owner_id == user.pk:
        return set(base)
    if order.user_id == user.pk:
        # Kunden dürfen nur stornieren, solange das Restaurant noch nicht bestätigt hat.
        return {S.CANCELLED} if order.status == S.PENDING else set()
    return set()


def change_status(order: Order, new_status: str, user, *, guest: bool = False) -> Order:
    """Setzt den Status, protokolliert ihn und passt die Zahlung an (Barzahlung bei Zustellung, Erstattung bei Stornierung)."""
    if new_status not in allowed_transitions(user, order, guest=guest):
        raise TransitionNotAllowed(
            f"Der Wechsel von „{order.get_status_display()}“ zu „{OrderStatus(new_status).label}“ ist nicht erlaubt."
        )
    order.status = new_status
    order.save(update_fields=["status", "updated_at"])
    OrderStatusEvent.objects.create(order=order, status=new_status, changed_by=user if user.is_authenticated else None)

    payment = order.payment
    if new_status == S.DELIVERED and payment.method == PaymentMethod.CASH and payment.status == PaymentStatus.PENDING:
        payment.status = PaymentStatus.PAID  # Bargeld bei Zustellung kassiert
        payment.save(update_fields=["status", "updated_at"])
    elif new_status == S.CANCELLED:
        payment.status = PaymentStatus.REFUNDED if payment.status == PaymentStatus.PAID else PaymentStatus.VOID
        payment.save(update_fields=["status", "updated_at"])
    return order
