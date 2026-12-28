"""Flüchtiger Browser-Zustand (Warenkorb, Lieferadresse, Gast-Favoriten, Gast-Bestellschlüssel) serverseitig.

Statt `localStorage` liegt der Zustand in der Django-Session. Der Browser hält nur das httpOnly-Session-Cookie,
das JavaScript nicht lesen kann. Die Daten sind bewusst klein und streng begrenzt, damit niemand die
Session-Tabelle mit beliebigen Inhalten füllen kann.
"""

from drf_spectacular.utils import extend_schema
from rest_framework import permissions, serializers
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .authentication import enforce_csrf

SESSION_KEY = "browser_state"
MAX_CART_LINES = 50
MAX_FAVORITES = 200
MAX_GUEST_ORDERS = 10


class AddressStateSerializer(serializers.Serializer):
    street = serializers.CharField(max_length=200)
    zip = serializers.CharField(max_length=20)
    city = serializers.CharField(max_length=100)


class BrowserStateSerializer(serializers.Serializer):
    """Jedes Feld ist optional: Es wird nur ersetzt, was gesendet wird."""

    cart = serializers.ListField(child=serializers.DictField(), max_length=MAX_CART_LINES, required=False)
    address = AddressStateSerializer(allow_null=True, required=False)
    favorites = serializers.ListField(child=serializers.CharField(max_length=40), max_length=MAX_FAVORITES, required=False)
    guestOrders = serializers.DictField(  # noqa: N815 - Feldname gehört zur API
        child=serializers.CharField(max_length=200), required=False
    )

    def validate_guestOrders(self, value: dict) -> dict:  # noqa: N802
        if len(value) > MAX_GUEST_ORDERS:
            raise serializers.ValidationError(f"Höchstens {MAX_GUEST_ORDERS} Bestellungen.")
        return value

    def validate_cart(self, value: list) -> list:
        # Ein Warenkorb-Eintrag ist klein; große Einträge sind Missbrauch, keine echten Bestellungen.
        if len(str(value)) > 20_000:
            raise serializers.ValidationError("Der Warenkorb ist zu groß.")
        return value


class BrowserStateView(APIView):
    """Liest und ersetzt den Browser-Zustand dieser Sitzung (auch für Gäste)."""

    permission_classes = [permissions.AllowAny]
    authentication_classes: list = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "browser_state"

    @extend_schema(responses=BrowserStateSerializer)
    def get(self, request):
        return Response(request.session.get(SESSION_KEY, {}))

    @extend_schema(request=BrowserStateSerializer, responses=BrowserStateSerializer)
    def put(self, request):
        # Anonyme Anfragen haben keine DRF-Authentifizierung, die CSRF prüft; die Session ist aber ein Cookie.
        enforce_csrf(request)
        serializer = BrowserStateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        state = {**request.session.get(SESSION_KEY, {}), **serializer.validated_data}
        request.session[SESSION_KEY] = state
        return Response(state)
