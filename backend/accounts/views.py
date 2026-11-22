from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import generics, permissions, serializers, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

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
    serializer_class = EmailOrUsernameTokenSerializer


class RefreshView(TokenRefreshView):
    serializer_class = SafeTokenRefreshSerializer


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
