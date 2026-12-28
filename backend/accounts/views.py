from django.middleware.csrf import get_token
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import generics, permissions, serializers, status, viewsets
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from django.conf import settings

from .authentication import enforce_csrf
from .cookies import clear_auth_cookies, set_auth_cookies
from .models import Address
from .serializers import (
    AddressSerializer,
    EmailOrUsernameTokenSerializer,
    RegisterSerializer,
    SafeTokenRefreshSerializer,
    UserSerializer,
)


class HealthView(APIView):
    """Einfacher Statusendpunkt, um die Verbindung Frontend <-> Backend zu prüfen."""

    permission_classes = [permissions.AllowAny]
    authentication_classes: list = []

    @extend_schema(
        responses=inline_serializer(
            "Health", {"status": serializers.CharField(), "service": serializers.CharField()}
        )
    )
    def get(self, request):
        return Response({"status": "ok", "service": "randomfood-backend"})


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    authentication_classes: list = []


class LoginView(TokenObtainPairView):
    """Meldet an (Benutzername oder E-Mail). Die Tokens kommen als httpOnly-Cookies, nie im Antworttext."""

    serializer_class = EmailOrUsernameTokenSerializer
    authentication_classes: list = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"  # bremst das Durchprobieren von Passwörtern

    @extend_schema(responses=UserSerializer)
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError as error:
            raise InvalidToken(error.args[0]) from error
        tokens = serializer.validated_data
        response = Response(UserSerializer(serializer.user).data)
        set_auth_cookies(response, tokens["access"], tokens["refresh"])
        return response


class RefreshView(TokenRefreshView):
    """Erneuert die Tokens aus dem Refresh-Cookie (Browser) oder aus `refresh` im Body (API-Clients)."""

    serializer_class = SafeTokenRefreshSerializer
    authentication_classes: list = []

    @extend_schema(responses=inline_serializer("Refreshed", {"detail": serializers.CharField()}))
    def post(self, request, *args, **kwargs):
        cookie = request.COOKIES.get(settings.AUTH_COOKIE_REFRESH)
        if cookie:
            enforce_csrf(request)
        raw = cookie or request.data.get("refresh")
        if not raw:
            raise InvalidToken("Kein Refresh-Token vorhanden.")
        serializer = self.get_serializer(data={"refresh": raw})
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError as error:
            raise InvalidToken(error.args[0]) from error
        tokens = serializer.validated_data
        response = Response({"detail": "ok"})
        set_auth_cookies(response, tokens["access"], tokens.get("refresh"))
        return response


class LogoutView(APIView):
    """Löscht die Cookies und sperrt den Refresh-Token, damit er auch kopiert nicht mehr funktioniert."""

    permission_classes = [permissions.AllowAny]
    authentication_classes: list = []

    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        raw = request.COOKIES.get(settings.AUTH_COOKIE_REFRESH)
        if raw:
            enforce_csrf(request)
            try:
                RefreshToken(raw).blacklist()
            except TokenError:
                pass  # schon abgelaufen oder gesperrt: nichts mehr zu tun
        response = Response(status=status.HTTP_204_NO_CONTENT)
        clear_auth_cookies(response)
        return response


class CsrfView(APIView):
    """Liefert das CSRF-Token (und setzt das passende Cookie). Das Frontend schickt es bei ändernden Anfragen im Header."""

    permission_classes = [permissions.AllowAny]
    authentication_classes: list = []

    @extend_schema(responses=inline_serializer("Csrf", {"csrfToken": serializers.CharField()}))
    def get(self, request):
        return Response({"csrfToken": get_token(request._request)})


class MeView(generics.RetrieveUpdateAPIView):
    """Eigenes Profil lesen und ändern (außer Rolle und Benutzername)."""

    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        return self.request.user


class AddressViewSet(viewsets.ModelViewSet):
    """Adressen gehören immer dem angemeldeten Benutzer; fremde Adressen sind nicht erreichbar (404)."""

    serializer_class = AddressSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)
