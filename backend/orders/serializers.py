from datetime import datetime, timedelta
from decimal import Decimal

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import (
    IssueReason,
    IssueReport,
    IssueStatus,
    Order,
    OrderItem,
    OrderStatus,
    OrderStatusEvent,
    Payment,
    PaymentMethod,
)
from .services.issues import can_report, can_resolve, is_reporter, suggested_refund
from .services.pricing import PricedCart
from .services.status import allowed_transitions

MAX_TIP = Decimal("50")


class CartLineSerializer(serializers.Serializer):
    """Eine Warenkorbposition. Enthält bewusst keine Preise: die berechnet nur der Server."""

    type = serializers.ChoiceField(choices=["dish", "menu"])
    dish = serializers.IntegerField(min_value=1, required=False)
    dishes = serializers.ListField(child=serializers.IntegerField(min_value=1), required=False, min_length=2, max_length=4)
    options = serializers.ListField(child=serializers.SlugField(), default=list, max_length=12)
    quantity = serializers.IntegerField(min_value=1, max_value=20, default=1)
    note = serializers.CharField(max_length=140, allow_blank=True, default="")

    def validate(self, attrs):
        if attrs["type"] == "dish":
            if "dish" not in attrs:
                raise serializers.ValidationError({"dish": "Dieses Feld ist erforderlich."})
            attrs.pop("dishes", None)
        else:
            dishes = attrs.get("dishes")
            if not dishes:
                raise serializers.ValidationError({"dishes": "Dieses Feld ist erforderlich."})
            if len(set(dishes)) != len(dishes):
                raise serializers.ValidationError({"dishes": "Gerichte dürfen nicht doppelt vorkommen."})
            attrs.pop("dish", None)
            attrs["options"] = []
        return attrs


class QuoteRequestSerializer(serializers.Serializer):
    lines = CartLineSerializer(many=True, allow_empty=True, max_length=30)
    tip = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=Decimal("0"), max_value=MAX_TIP, default=Decimal("0"))
    scheduled_for = serializers.DateTimeField(required=False, allow_null=True, default=None)


class DeliverySerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=30)
    street = serializers.CharField(max_length=120)
    zip_code = serializers.CharField(max_length=10)
    city = serializers.CharField(max_length=80)
    note = serializers.CharField(max_length=300, allow_blank=True, default="")

    def validate_phone(self, value: str) -> str:
        if sum(c.isdigit() for c in value) < 6:
            raise serializers.ValidationError("Bitte eine gültige Telefonnummer angeben.")
        return value

    def validate_zip_code(self, value: str) -> str:
        if not (value.isdigit() and len(value) == 5):
            raise serializers.ValidationError("Bitte eine 5-stellige Postleitzahl angeben.")
        return value


class OrderCreateSerializer(serializers.Serializer):
    lines = CartLineSerializer(many=True, allow_empty=False, max_length=30)
    delivery = DeliverySerializer()
    payment_method = serializers.ChoiceField(choices=PaymentMethod.choices)
    tip = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=Decimal("0"), max_value=MAX_TIP, default=Decimal("0"))
    scheduled_for = serializers.DateTimeField(required=False, allow_null=True, default=None)
    idempotency_key = serializers.UUIDField(required=False, allow_null=True, default=None)


class IssueCreateSerializer(serializers.Serializer):
    reason = serializers.ChoiceField(choices=IssueReason.choices)
    items = serializers.ListField(child=serializers.IntegerField(min_value=1), max_length=20, required=False, default=list)
    message = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class IssueResolveSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["approve", "reject"])
    refund_amount = serializers.DecimalField(max_digits=9, decimal_places=2, min_value=0, required=False, allow_null=True)
    note = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")


class StatusChangeSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=OrderStatus.choices)


def quote_payload(cart: PricedCart) -> dict:
    """Antwortformat der Preisvorschau; Beträge als Strings, damit nichts durch Fließkommazahlen verfälscht wird."""
    return {
        "restaurant": cart.restaurant.slug if cart.restaurant else None,
        "lines": [
            {
                "kind": l.kind,
                "name": l.name,
                "unit_price": f"{l.unit_price:.2f}",
                "quantity": l.quantity,
                "line_total": f"{l.line_total:.2f}",
                "available": l.available,
                "note": l.note,
                "options": l.options,
                "components": l.components,
            }
            for l in cart.lines
        ],
        "subtotal": f"{cart.subtotal:.2f}",
        "delivery_fee": f"{cart.delivery_fee:.2f}",
        "tip": f"{cart.tip:.2f}",
        "total": f"{cart.total:.2f}",
        "min_order": f"{cart.min_order:.2f}",
        "min_order_missing": f"{cart.min_order_missing:.2f}",
        "is_open": cart.status.get("is_open"),
        "open_until": cart.status.get("open_until"),
        "next_open": cart.status.get("next_open"),
        "schedule_error": cart.schedule_error,
        "issues": cart.issues,
    }


class OrderItemSerializer(serializers.ModelSerializer):
    dish = serializers.IntegerField(source="menu_item_id", allow_null=True, read_only=True)

    class Meta:
        model = OrderItem
        fields = ["id", "dish", "kind", "name", "unit_price", "quantity", "line_total", "note", "options", "components"]


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ["method", "status", "amount"]


class StatusEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderStatusEvent
        fields = ["status", "created_at"]


class IssueSerializer(serializers.ModelSerializer):
    reason_label = serializers.CharField(source="get_reason_display", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    items = serializers.SerializerMethodField()
    suggested_refund = serializers.SerializerMethodField()

    class Meta:
        model = IssueReport
        fields = [
            "reason",
            "reason_label",
            "items",
            "message",
            "status",
            "status_label",
            "refund_amount",
            "suggested_refund",
            "resolution_note",
            "created_at",
            "resolved_at",
        ]

    def get_items(self, obj: IssueReport) -> list[int]:
        return sorted(i.pk for i in obj.items.all())

    def get_suggested_refund(self, obj: IssueReport) -> str:
        return f"{suggested_refund(obj):.2f}"  # String wie alle Beträge der API


class OrderSerializer(serializers.ModelSerializer):
    id = serializers.CharField(source="reference", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    restaurant = serializers.SlugRelatedField(slug_field="slug", read_only=True)
    restaurant_phone = serializers.CharField(source="restaurant.phone", read_only=True)
    items = OrderItemSerializer(many=True, read_only=True)
    payment = PaymentSerializer(read_only=True)
    history = StatusEventSerializer(source="events", many=True, read_only=True)
    delivery = serializers.SerializerMethodField()
    allowed_next = serializers.SerializerMethodField()
    estimated_arrival = serializers.SerializerMethodField()
    guest = serializers.SerializerMethodField()
    access_token = serializers.SerializerMethodField()
    issue = serializers.SerializerMethodField()
    can_report_issue = serializers.SerializerMethodField()
    can_resolve_issue = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "id",
            "status",
            "status_label",
            "created_at",
            "scheduled_for",
            "estimated_arrival",
            "restaurant",
            "restaurant_name",
            "restaurant_phone",
            "items",
            "subtotal",
            "delivery_fee",
            "tip",
            "total",
            "delivery",
            "payment",
            "history",
            "allowed_next",
            "guest",
            "access_token",
            "issue",
            "can_report_issue",
            "can_resolve_issue",
        ]

    @extend_schema_field(IssueSerializer(allow_null=True))
    def get_issue(self, obj: Order) -> dict | None:
        issue = getattr(obj, "issue", None)
        return IssueSerializer(issue).data if issue else None

    def get_can_report_issue(self, obj: Order) -> bool:
        request = self.context.get("request")
        user = request.user if request else None
        return is_reporter(user, obj, guest=bool(self.context.get("guest_access"))) and can_report(obj)

    def get_can_resolve_issue(self, obj: Order) -> bool:
        request = self.context.get("request")
        issue = getattr(obj, "issue", None)
        return bool(request and issue and issue.status == IssueStatus.OPEN and can_resolve(request.user, obj))

    def get_delivery(self, obj: Order) -> dict:
        return {
            "name": obj.contact_name,
            "email": obj.contact_email,
            "phone": obj.contact_phone,
            "street": obj.street,
            "zip_code": obj.zip_code,
            "city": obj.city,
            "note": obj.note,
        }

    def get_allowed_next(self, obj: Order) -> list[str]:
        """Statuswechsel, die der anfragende Benutzer (oder Gast mit Link) für diese Bestellung durchführen darf."""
        request = self.context.get("request")
        if request is None:
            return []
        return sorted(allowed_transitions(request.user, obj, guest=bool(self.context.get("guest_access"))))

    def get_estimated_arrival(self, obj: Order) -> datetime:
        return obj.scheduled_for or obj.created_at + timedelta(minutes=obj.restaurant.eta_max)

    def get_guest(self, obj: Order) -> bool:
        return obj.user_id is None

    def get_access_token(self, obj: Order) -> str | None:
        """Den geheimen Schlüssel gibt es nur direkt nach dem Anlegen einer Gast-Bestellung."""
        return obj.access_token if self.context.get("include_token") and obj.user_id is None else None
