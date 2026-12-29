import secrets

from django.conf import settings
from django.db import models


class OrderStatus(models.TextChoices):
    PENDING = "pending", "Ausstehend"
    CONFIRMED = "confirmed", "Bestätigt"
    PREPARING = "preparing", "In Vorbereitung"
    READY = "ready", "Bereit zur Lieferung"
    ON_THE_WAY = "on_the_way", "Unterwegs"
    DELIVERED = "delivered", "Zugestellt"
    CANCELLED = "cancelled", "Storniert"


class PaymentMethod(models.TextChoices):
    CARD = "card", "Kreditkarte (simuliert)"
    PAYPAL = "paypal", "PayPal (simuliert)"
    CASH = "cash", "Barzahlung bei Lieferung"


class PaymentStatus(models.TextChoices):
    PENDING = "pending", "Offen"
    PAID = "paid", "Bezahlt"
    FAILED = "failed", "Fehlgeschlagen"
    REFUNDED = "refunded", "Erstattet"
    VOID = "void", "Hinfällig"


def new_access_token() -> str:
    """Geheimer Zugriffsschlüssel für Gast-Bestellungen (URL-sicher, nicht erratbar)."""
    return secrets.token_urlsafe(24)


def new_reference() -> str:
    """Kurze, schwer zu erratende Bestellnummer, z. B. RF-7K3QX9PD."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "RF-" + "".join(secrets.choice(alphabet) for _ in range(8))


class Order(models.Model):
    reference = models.CharField(max_length=16, unique=True, default=new_reference, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="orders")
    restaurant = models.ForeignKey("restaurants.Restaurant", on_delete=models.PROTECT, related_name="orders")
    restaurant_name = models.CharField(max_length=120)  # Snapshot
    status = models.CharField(max_length=20, choices=OrderStatus.choices, default=OrderStatus.PENDING)
    # Wer die Bestellung ohne Konto aufgegeben hat, greift mit diesem Schlüssel zu (siehe OrderViewSet).
    access_token = models.CharField(max_length=40, default=new_access_token, editable=False)
    scheduled_for = models.DateTimeField(null=True, blank=True, help_text="Wunschzeit; leer = so schnell wie möglich")

    subtotal = models.DecimalField(max_digits=9, decimal_places=2)
    delivery_fee = models.DecimalField(max_digits=6, decimal_places=2)
    tip = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=9, decimal_places=2)

    # Lieferdaten als Snapshot, damit spätere Profiländerungen die Bestellung nicht verändern.
    contact_name = models.CharField(max_length=120)
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=30)
    street = models.CharField(max_length=120)
    zip_code = models.CharField(max_length=10)
    city = models.CharField(max_length=80)
    note = models.CharField(max_length=300, blank=True)

    # Schützt vor Doppelbestellungen bei Doppelklick oder Netzwerk-Wiederholung.
    idempotency_key = models.UUIDField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "idempotency_key"],
                condition=models.Q(idempotency_key__isnull=False),
                name="unique_idempotency_key_per_user",
            ),
            models.UniqueConstraint(
                fields=["idempotency_key"],
                condition=models.Q(idempotency_key__isnull=False, user__isnull=True),
                name="unique_idempotency_key_for_guests",
            ),
            models.CheckConstraint(condition=models.Q(total__gte=0), name="order_total_non_negative"),
        ]

    def __str__(self) -> str:
        return self.reference


class OrderItem(models.Model):
    """Positionen sind Snapshots: Katalogänderungen verändern bestehende Bestellungen nicht."""

    class Kind(models.TextChoices):
        DISH = "dish", "Gericht"
        MENU = "menu", "Menü"

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    menu_item = models.ForeignKey("catalog.MenuItem", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    name = models.CharField(max_length=120)
    unit_price = models.DecimalField(max_digits=8, decimal_places=2)
    quantity = models.PositiveSmallIntegerField()
    line_total = models.DecimalField(max_digits=9, decimal_places=2)
    note = models.CharField(max_length=140, blank=True)  # Wunsch an die Küche, z. B. „ohne Zwiebeln“
    options = models.JSONField(default=list, blank=True)  # [{"id", "group", "name", "price"}]
    components = models.JSONField(default=list, blank=True)  # Menü: [{"course", "dish", "name", "choice", "price"}]

    class Meta:
        ordering = ["order", "id"]


class OrderStatusEvent(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="events")
    status = models.CharField(max_length=20, choices=OrderStatus.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["created_at", "id"]


class IssueReason(models.TextChoices):
    MISSING_ITEM = "missing_item", "Artikel fehlt"
    WRONG_ITEM = "wrong_item", "Falsch geliefert"
    LATE = "late", "Zu spät"
    QUALITY = "quality", "Kalt oder mangelhaft"
    OTHER = "other", "Sonstiges"


class IssueStatus(models.TextChoices):
    OPEN = "open", "Offen"
    APPROVED = "approved", "Erstattet"
    REJECTED = "rejected", "Abgelehnt"


class IssueReport(models.Model):
    """Meldung eines Problems mit einer gelieferten Bestellung; höchstens eine je Bestellung."""

    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="issue")
    reason = models.CharField(max_length=20, choices=IssueReason.choices)
    items = models.ManyToManyField(OrderItem, blank=True, related_name="+")
    message = models.CharField(max_length=500, blank=True)
    status = models.CharField(max_length=10, choices=IssueStatus.choices, default=IssueStatus.OPEN)
    refund_amount = models.DecimalField(max_digits=9, decimal_places=2, default=0)
    resolution_note = models.CharField(max_length=300, blank=True)
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(refund_amount__gte=0), name="issue_refund_non_negative"),
        ]

    def __str__(self) -> str:
        return f"{self.order.reference}: {self.get_reason_display()}"


class Payment(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="payment")
    method = models.CharField(max_length=10, choices=PaymentMethod.choices)
    status = models.CharField(max_length=10, choices=PaymentStatus.choices, default=PaymentStatus.PENDING)
    amount = models.DecimalField(max_digits=9, decimal_places=2)
    provider_reference = models.CharField(max_length=60, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
