from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, permissions, serializers, status, viewsets
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from restaurants.models import Restaurant

from .models import GeneratedMenu, GeneratedMenuItem, SavedMenu
from .serializers import (
    MenuStateSerializer,
    SavedMenuSerializer,
    StatelessRequestSerializer,
    SwapRequestSerializer,
    menu_payload,
    resolve_menu,
    to_settings,
)
from .services.catalog import load_catalog
from .services.generator import Failure, generate_menu, suggest_menus, swap_course, validate_menu

MAX_SAVED_MENUS = 50


def failure_response(failure: Failure) -> Response:
    """Kein passendes Menü: 422 mit verständlicher Erklärung und Alternativen (nichts wird erfunden)."""
    return Response(
        {"reason": failure.reason, "message": failure.message, "suggestions": failure.suggestions},
        status=status.HTTP_422_UNPROCESSABLE_ENTITY,
    )


class GeneratorView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes: list = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "generator"


class GenerateView(GeneratorView):
    @extend_schema(request=StatelessRequestSerializer, responses={200: None, 422: None})
    def post(self, request):
        data = _validated(StatelessRequestSerializer, request.data)
        settings = to_settings(data["settings"])
        catalog = load_catalog()
        current = resolve_menu(data["menu"], catalog) if data.get("menu") else None
        result = generate_menu(settings, catalog, current=current)
        if isinstance(result, Failure):
            return failure_response(result)
        return Response(menu_payload(result, validate_menu(result, settings)))


class SwapView(GeneratorView):
    @extend_schema(request=SwapRequestSerializer, responses={200: None, 422: None})
    def post(self, request):
        data = _validated(SwapRequestSerializer, request.data)
        settings = to_settings(data["settings"])
        catalog = load_catalog()
        menu = resolve_menu(data["menu"], catalog)
        if data["course"] not in {s.course for s in menu.slots}:
            raise serializers.ValidationError({"course": "Dieser Gang ist nicht Teil des Menüs."})
        result = swap_course(menu, data["course"], settings, catalog)
        if isinstance(result, Failure):
            return failure_response(result)
        return Response(menu_payload(result, validate_menu(result, settings)))


class ValidateView(GeneratorView):
    """Prüft ein Menü erneut gegen (geänderte) Einstellungen: Budget, Ernährung, Allergene, Verfügbarkeit."""

    @extend_schema(request=StatelessRequestSerializer, responses={200: None})
    def post(self, request):
        data = _validated(StatelessRequestSerializer, request.data)
        if not data.get("menu"):
            raise serializers.ValidationError({"menu": "Dieses Feld ist erforderlich."})
        menu = resolve_menu(data["menu"], load_catalog())
        return Response({"issues": validate_menu(menu, to_settings(data["settings"]))})


class SuggestionsView(GeneratorView):
    @extend_schema(responses={200: None})
    def get(self, request):
        try:
            count = min(max(int(request.query_params.get("count", 3)), 1), 6)
        except ValueError:
            count = 3
        suggestions = suggest_menus(load_catalog(), count=count)
        return Response([{"cuisine": cuisine, "menu": menu_payload(menu)} for cuisine, menu in suggestions])


def _validated(serializer_class, raw) -> dict:
    serializer = serializer_class(data=raw)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


class SavedMenuViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    """Gespeicherte Menüs des angemeldeten Benutzers. Fremde Menüs sind nicht erreichbar (404)."""

    serializer_class = SavedMenuSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        return (
            SavedMenu.objects.filter(user=self.request.user)
            .select_related("menu__restaurant")
            .prefetch_related("menu__items")
        )

    @extend_schema(request=None)
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        if self.get_queryset().count() >= MAX_SAVED_MENUS:
            raise serializers.ValidationError({"detail": f"Du kannst höchstens {MAX_SAVED_MENUS} Menüs speichern."})
        menu_data = _validated(MenuStateSerializer, request.data.get("menu") or {})
        name = str(request.data.get("name", "")).strip()[:80]
        menu = resolve_menu(menu_data, load_catalog())

        unavailable = [s.dish.name for s in menu.slots if not s.dish.available]
        if unavailable:
            raise serializers.ValidationError({"menu": f"Nicht mehr verfügbar: {', '.join(unavailable)}."})

        generated = GeneratedMenu.objects.create(
            restaurant=Restaurant.objects.get(slug=menu.restaurant),
            total_price=menu.total,  # Preise stammen aus der Datenbank, nicht vom Client
            settings=request.data.get("settings") if isinstance(request.data.get("settings"), dict) else {},
        )
        GeneratedMenuItem.objects.bulk_create(
            GeneratedMenuItem(
                menu=generated, menu_item_id=s.dish.id, course=s.course, position=i, name=s.dish.name, price=s.dish.price
            )
            for i, s in enumerate(menu.slots)
        )
        saved = SavedMenu.objects.create(user=request.user, menu=generated, name=name)
        return Response(SavedMenuSerializer(saved).data, status=status.HTTP_201_CREATED)

    def perform_destroy(self, instance):
        instance.menu.delete()  # entfernt per Kaskade auch den SavedMenu-Eintrag
