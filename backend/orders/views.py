import hmac

from django.db import IntegrityError, transaction
from django.db.models import Prefetch, Q
from django.http import Http404
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.models import UserRole

from .models import IssueReport, Order, OrderItem, OrderStatus, OrderStatusEvent, Payment
from .serializers import (
    IssueCreateSerializer,
    IssueResolveSerializer,
    OrderCreateSerializer,
    OrderSerializer,
    QuoteRequestSerializer,
    StatusChangeSerializer,
    quote_payload,
)
from .services.issues import IssueError, create_issue, is_reporter, resolve_issue
from .services.payments import PaymentFailed, get_gateway
from .services.pricing import PricingError, UnavailableError, price_cart
from .services.status import TRANSITIONS, TransitionNotAllowed, allowed_transitions, change_status


class QuoteView(APIView):
    """Berechnet einen Warenkorb serverseitig (Vorschau, ändert nichts)."""

    permission_classes = [permissions.AllowAny]
    authentication_classes: list = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "quote"

    @extend_schema(request=QuoteRequestSerializer, responses={200: None})
    def post(self, request):
        serializer = QuoteRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            cart = price_cart(data["lines"], strict=False, tip=data["tip"], scheduled_for=data["scheduled_for"])
        except PricingError as e:
            raise serializers.ValidationError({"detail": str(e)}) from e
        return Response(quote_payload(cart))


class OrderViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    """Bestellungen.

    Sichtbar sind eigene Bestellungen sowie – für Restaurant-Benutzer – Bestellungen der eigenen
    Restaurants; Administratoren sehen alle. Gäste greifen mit dem geheimen Schlüssel ihrer Bestellung
    (`?token=…`) auf genau diese eine Bestellung zu. Alles andere liefert 404.
    """

    serializer_class = OrderSerializer
    pagination_class = None
    lookup_field = "reference"
    throttle_classes = [ScopedRateThrottle]

    @property
    def throttle_scope(self) -> str:
        # Gast-Bestellungen sind strenger begrenzt (Missbrauchsschutz ohne Konto).
        if getattr(self, "action", None) == "create" and not self.request.user.is_authenticated:
            return "guest_orders"
        return "orders"

    def get_permissions(self):
        if self.action == "list":
            return [permissions.IsAuthenticated()]
        if self.action == "claim":
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]  # create (auch Gäste); retrieve/status prüft get_object

    def _base_queryset(self):
        return Order.objects.select_related("restaurant", "payment", "issue").prefetch_related(
            "items", "events", Prefetch("issue__items", queryset=OrderItem.objects.all())
        )

    def get_queryset(self):
        user = self.request.user
        qs = self._base_queryset()
        if not user.is_authenticated:
            return qs.none()
        is_admin = user.is_superuser or user.role == UserRole.ADMIN
        if is_admin:
            pass
        elif user.role == UserRole.RESTAURANT:
            qs = qs.filter(Q(user=user) | Q(restaurant__owner=user))
        else:
            qs = qs.filter(user=user)

        # Listenfilter (wirken nur auf die ohnehin erlaubte Menge): scope=mine|restaurant, status, restaurant
        p = self.request.query_params
        if p.get("scope") == "mine":
            qs = qs.filter(user=user)
        elif p.get("scope") == "restaurant" and not is_admin:
            qs = qs.filter(restaurant__owner=user)
        if p.get("status") in OrderStatus.values:
            qs = qs.filter(status=p["status"])
        if restaurant := p.get("restaurant"):
            qs = qs.filter(restaurant__slug=restaurant)
        return qs

    def _token_matches(self, order: Order) -> bool:
        token = self.request.query_params.get("token", "")
        return bool(token) and hmac.compare_digest(order.access_token, token)

    def get_object(self):
        """Eigene/erlaubte Bestellung oder – für Gäste – genau die Bestellung, deren Schlüssel mitgeschickt wurde."""
        reference = self.kwargs["reference"]
        if self.request.user.is_authenticated:
            try:
                order = self.get_queryset().get(reference=reference)
            except Order.DoesNotExist:
                order = None
            if order is not None:
                self.guest_access = False
                return order
        order = self._base_queryset().filter(reference=reference, user__isnull=True).first()
        if order is not None and self._token_matches(order):
            self.guest_access = True
            return order
        raise Http404

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["guest_access"] = getattr(self, "guest_access", False)
        return context

    @extend_schema(request=OrderCreateSerializer, responses={201: OrderSerializer})
    def create(self, request, *args, **kwargs):
        """Legt eine Bestellung an (Gast oder Konto); derselbe `idempotency_key` liefert dieselbe Bestellung zurück."""
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        key = data["idempotency_key"]
        user = request.user if request.user.is_authenticated else None

        if key and (existing := Order.objects.filter(user=user, idempotency_key=key).first()):
            return Response(self._render(existing, user), status=status.HTTP_200_OK)  # Wiederholung: gleiche Bestellung

        try:
            with transaction.atomic():
                order = self._place(user, data)
        except UnavailableError as e:
            return Response({"detail": str(e), "unavailable": e.names}, status=status.HTTP_409_CONFLICT)
        except PricingError as e:
            raise serializers.ValidationError({"detail": str(e)}) from e
        except PaymentFailed as e:
            return Response({"detail": str(e)}, status=status.HTTP_402_PAYMENT_REQUIRED)
        except IntegrityError:
            # Parallele Anfrage mit demselben Idempotency-Key war schneller.
            if key and (existing := Order.objects.filter(user=user, idempotency_key=key).first()):
                return Response(self._render(existing, user), status=status.HTTP_200_OK)
            raise
        return Response(self._render(order, user), status=status.HTTP_201_CREATED)

    def _render(self, order: Order, user) -> dict:
        order = self._base_queryset().get(pk=order.pk)
        context = {**self.get_serializer_context(), "include_token": user is None, "guest_access": user is None}
        return OrderSerializer(order, context=context).data

    def _place(self, user, data: dict) -> Order:
        # Preise werden hier, innerhalb der Transaktion, aus der Datenbank berechnet.
        cart = price_cart(data["lines"], strict=True, tip=data["tip"], scheduled_for=data["scheduled_for"])
        d = data["delivery"]
        order = Order.objects.create(
            user=user,
            restaurant=cart.restaurant,
            restaurant_name=cart.restaurant.name,
            scheduled_for=data["scheduled_for"],
            subtotal=cart.subtotal,
            delivery_fee=cart.delivery_fee,
            tip=cart.tip,
            total=cart.total,
            contact_name=d["name"],
            contact_email=d["email"],
            contact_phone=d["phone"],
            street=d["street"],
            zip_code=d["zip_code"],
            city=d["city"],
            note=d["note"],
            idempotency_key=data["idempotency_key"],
        )
        OrderItem.objects.bulk_create(
            OrderItem(
                order=order,
                menu_item_id=line.menu_item_id,
                kind=line.kind,
                name=line.name,
                unit_price=line.unit_price,
                quantity=line.quantity,
                line_total=line.line_total,
                note=line.note,
                options=line.options,
                components=line.components,
            )
            for line in cart.lines
        )
        result = get_gateway().charge(method=data["payment_method"], amount=order.total, order_reference=order.reference)
        Payment.objects.create(
            order=order,
            method=data["payment_method"],
            status=result.status,
            amount=order.total,
            provider_reference=result.provider_reference,
        )
        OrderStatusEvent.objects.create(order=order, status=OrderStatus.PENDING, changed_by=user)
        return order

    @extend_schema(request=StatusChangeSerializer, responses={200: OrderSerializer})
    @action(detail=True, methods=["post"], url_path="status")
    def set_status(self, request, reference=None):
        """Statuswechsel nach Rolle; Regeln stehen in `orders.services.status`."""
        order = self.get_object()
        serializer = StatusChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target = serializer.validated_data["status"]
        guest = getattr(self, "guest_access", False)

        if target not in TRANSITIONS[order.status]:
            return Response(
                {"detail": f"Der Wechsel von „{order.get_status_display()}“ zu „{OrderStatus(target).label}“ ist nicht möglich."},
                status=status.HTTP_409_CONFLICT,
            )
        if target not in allowed_transitions(request.user, order, guest=guest):
            return Response({"detail": "Dazu hast du keine Berechtigung."}, status=status.HTTP_403_FORBIDDEN)
        try:
            change_status(order, target, request.user, guest=guest)
        except TransitionNotAllowed as e:  # pragma: no cover (oben bereits geprüft)
            return Response({"detail": str(e)}, status=status.HTTP_409_CONFLICT)
        order = self._base_queryset().get(pk=order.pk)
        return Response(OrderSerializer(order, context=self.get_serializer_context()).data)

    @extend_schema(request=IssueCreateSerializer, responses={201: OrderSerializer})
    @action(detail=True, methods=["post"], url_path="issue")
    def report_issue(self, request, reference=None):
        """Meldet ein Problem mit der gelieferten Bestellung (Besitzer oder Gast mit Schlüssel)."""
        order = self.get_object()
        if not is_reporter(request.user, order, guest=bool(getattr(self, "guest_access", False))):
            return Response({"detail": "Nur wer bestellt hat, kann ein Problem melden."}, status=status.HTTP_403_FORBIDDEN)
        serializer = IssueCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            create_issue(order, reason=data["reason"], item_ids=data["items"], message=data["message"])
        except IssueError as e:
            return Response({"detail": str(e)}, status=status.HTTP_409_CONFLICT)
        order = self._base_queryset().get(pk=order.pk)
        return Response(OrderSerializer(order, context=self.get_serializer_context()).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=IssueResolveSerializer, responses={200: OrderSerializer})
    @action(detail=True, methods=["post"], url_path="issue/resolve")
    def resolve_issue(self, request, reference=None):
        """Restaurant oder Administrator entscheidet über die Meldung (Erstattung oder Ablehnung)."""
        order = self.get_object()
        issue = getattr(order, "issue", None)
        if issue is None:
            raise Http404
        serializer = IssueResolveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            resolve_issue(
                issue,
                request.user,
                approve=data["decision"] == "approve",
                refund_amount=data.get("refund_amount"),
                note=data["note"],
            )
        except PermissionError:
            return Response({"detail": "Dazu hast du keine Berechtigung."}, status=status.HTTP_403_FORBIDDEN)
        except IssueError as e:
            return Response({"detail": str(e)}, status=status.HTTP_409_CONFLICT)
        order = self._base_queryset().get(pk=order.pk)
        return Response(OrderSerializer(order, context=self.get_serializer_context()).data)

    @extend_schema(request=None, responses={200: OrderSerializer})
    @action(detail=True, methods=["post"], url_path="claim")
    def claim(self, request, reference=None):
        """Ordnet eine Gast-Bestellung nach Registrierung oder Login dem eigenen Konto zu (Schlüssel nötig)."""
        order = self._base_queryset().filter(reference=reference, user__isnull=True).first()
        if order is None or not self._token_matches(order):
            raise Http404
        order.user = request.user
        order.save(update_fields=["user", "updated_at"])
        self.guest_access = False
        order = self._base_queryset().get(pk=order.pk)
        return Response(OrderSerializer(order, context=self.get_serializer_context()).data)
