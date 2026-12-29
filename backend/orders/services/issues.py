"""Probleme mit gelieferten Bestellungen melden und bearbeiten (Erstattung).

Regeln an einer Stelle, damit API und Tests dieselben nutzen:
- Melden darf, wer die Bestellung sehen darf (Besitzer oder Gast mit Schlüssel), nur nach der Zustellung,
  höchstens einmal je Bestellung und innerhalb von `REPORT_WINDOW`.
- Entscheiden dürfen nur Restaurant-Konten der eigenen Bestellung und Administratoren, nie der Kunde selbst.
- Eine Erstattung ist nie höher als der Bestellwert. Geld wird hier nur verbucht (simulierter Zahlungsanbieter).
"""

from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from accounts.models import UserRole
from orders.models import IssueReport, IssueStatus, Order, OrderStatus, PaymentStatus

REPORT_WINDOW = timedelta(days=7)


class IssueError(Exception):
    """Die Aktion ist für diese Bestellung nicht erlaubt; die Meldung ist für den Nutzer gedacht."""


def can_report(order: Order, now=None) -> bool:
    now = now or timezone.now()
    if order.status != OrderStatus.DELIVERED or hasattr(order, "issue"):
        return False
    delivered = max((e.created_at for e in order.events.all() if e.status == OrderStatus.DELIVERED), default=order.updated_at)
    return now - delivered <= REPORT_WINDOW


def is_reporter(user, order: Order, *, guest: bool) -> bool:
    """Melden darf, wer die Bestellung aufgegeben hat: das Konto oder der Gast mit Schlüssel (nicht das Restaurant)."""
    if guest:
        return order.user_id is None
    return bool(user and user.is_authenticated and order.user_id == user.pk)


def can_resolve(user, order: Order) -> bool:
    """Restaurant der Bestellung oder Administrator; wer selbst bestellt hat, entscheidet nicht über die eigene Meldung."""
    if not user or not user.is_authenticated or order.user_id == user.pk:
        return False
    if user.is_superuser or user.role == UserRole.ADMIN:
        return True
    return user.role == UserRole.RESTAURANT and order.restaurant.owner_id == user.pk


@transaction.atomic
def create_issue(order: Order, *, reason: str, item_ids: list[int], message: str) -> IssueReport:
    if not can_report(order):
        raise IssueError("Für diese Bestellung kann kein Problem gemeldet werden.")
    items = list(order.items.filter(pk__in=item_ids))
    if len(items) != len(set(item_ids)):
        raise IssueError("Mindestens ein Artikel gehört nicht zu dieser Bestellung.")
    issue = IssueReport.objects.create(order=order, reason=reason, message=message)
    issue.items.set(items)
    return issue


def suggested_refund(issue: IssueReport) -> Decimal:
    """Vorschlag für die Erstattung: Summe der gemeldeten Artikel."""
    return sum((i.line_total for i in issue.items.all()), Decimal("0"))


@transaction.atomic
def resolve_issue(issue: IssueReport, user, *, approve: bool, refund_amount: Decimal | None, note: str) -> IssueReport:
    order = issue.order
    if not can_resolve(user, order):
        raise PermissionError
    if issue.status != IssueStatus.OPEN:
        raise IssueError("Diese Meldung wurde bereits entschieden.")
    amount = Decimal("0")
    if approve:
        amount = suggested_refund(issue) if refund_amount is None else refund_amount
        if amount <= 0:
            raise IssueError("Bitte gib einen Erstattungsbetrag über 0 € an.")
        if amount > order.total:
            raise IssueError("Die Erstattung darf den Bestellwert nicht übersteigen.")
    issue.status = IssueStatus.APPROVED if approve else IssueStatus.REJECTED
    issue.refund_amount = amount
    issue.resolution_note = note
    issue.resolved_by = user
    issue.resolved_at = timezone.now()
    issue.save()
    payment = order.payment
    if approve and amount >= payment.amount and payment.status == PaymentStatus.PAID:
        payment.status = PaymentStatus.REFUNDED
        payment.save(update_fields=["status", "updated_at"])
    return issue
