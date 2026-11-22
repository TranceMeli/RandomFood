from django.contrib.auth import get_user_model
from django.db.models import Count, ProtectedError, Q, Sum
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.models import Cuisine, MenuCategory, MenuItem
from orders.models import Order, OrderStatus
from restaurants.models import Restaurant

from .permissions import IsAdminUser, IsRestaurantStaff, is_admin, owned_restaurants
from .serializers import (
    HoursEntrySerializer,
    ManagedCategorySerializer,
    ManagedCuisineSerializer,
    ManagedMenuItemSerializer,
    ManagedRestaurantSerializer,
    ManagedUserSerializer,
    save_hours,
)

User = get_user_model()

OPEN_STATUSES = [OrderStatus.PENDING, OrderStatus.CONFIRMED, OrderStatus.PREPARING, OrderStatus.READY, OrderStatus.ON_THE_WAY]


class ManagedRestaurantViewSet(viewsets.ModelViewSet):
    """Eigene Restaurants verwalten (Admin: alle; nur Admins legen an oder löschen)."""

    serializer_class = ManagedRestaurantSerializer
    permission_classes = [IsRestaurantStaff]
    pagination_class = None
    lookup_field = "slug"
    http_method_names = ["get", "post", "patch", "put", "delete", "head", "options"]

    def get_queryset(self):
        return (
            owned_restaurants(self.request.user)
            .select_related("owner")
            .prefetch_related("cuisines", "opening_hours")
            .order_by("name")
        )

    def get_permissions(self):
        if self.action in {"create", "destroy"}:
            return [IsAdminUser()]
        return super().get_permissions()

    def destroy(self, request, *args, **kwargs):
        """Löscht ein Restaurant, solange keine Bestellungen oder gespeicherten Menüs daran hängen (sonst 409)."""
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "Dieses Restaurant hat Bestellungen oder gespeicherte Menüs und kann nicht gelöscht werden. Deaktiviere es stattdessen."},
                status=status.HTTP_409_CONFLICT,
            )

    @extend_schema(request=HoursEntrySerializer(many=True), responses={200: ManagedRestaurantSerializer})
    @action(detail=True, methods=["put"], url_path="hours")
    def hours(self, request, slug=None):
        """Ersetzt die Öffnungszeiten komplett; ein Eintrag je Wochentag, Ruhetage ohne Zeiten."""
        restaurant = self.get_object()
        serializer = HoursEntrySerializer(data=request.data, many=True)
        serializer.is_valid(raise_exception=True)
        days = [e["weekday"] for e in serializer.validated_data]
        if len(set(days)) != len(days):
            raise serializers.ValidationError({"detail": "Jeder Wochentag darf nur einmal vorkommen."})
        save_hours(restaurant, serializer.validated_data)
        restaurant = self.get_queryset().get(pk=restaurant.pk)
        return Response(self.get_serializer(restaurant).data)


class ManagedMenuItemViewSet(viewsets.ModelViewSet):
    """Speisekarte der eigenen Restaurants. Filter: restaurant (Slug), q."""

    serializer_class = ManagedMenuItemSerializer
    permission_classes = [IsRestaurantStaff]
    pagination_class = None
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        qs = (
            MenuItem.objects.filter(restaurant__in=owned_restaurants(self.request.user))
            .select_related("restaurant", "category", "dietary_type")
            .prefetch_related("allergens", "option_groups__options")
        )
        p = self.request.query_params
        if restaurant := p.get("restaurant"):
            qs = qs.filter(restaurant__slug=restaurant)
        if q := p.get("q", "").strip():
            qs = qs.filter(name__icontains=q)
        return qs.order_by("restaurant__name", "category__sort_order", "name")


class ManagedUserViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet):
    """Benutzerverwaltung (nur Admin): Rolle ändern, Konten sperren. Gelöscht wird nicht, nur deaktiviert."""

    serializer_class = ManagedUserSerializer
    permission_classes = [IsAdminUser]
    pagination_class = None
    http_method_names = ["get", "patch", "head", "options"]

    def get_queryset(self):
        qs = User.objects.order_by("username")
        p = self.request.query_params
        if role := p.get("role"):
            qs = qs.filter(role=role)
        if q := p.get("q", "").strip():
            qs = qs.filter(Q(username__icontains=q) | Q(email__icontains=q))
        return qs


class ManagedCuisineViewSet(viewsets.ModelViewSet):
    serializer_class = ManagedCuisineSerializer
    permission_classes = [IsAdminUser]
    pagination_class = None
    lookup_field = "slug"
    queryset = Cuisine.objects.all()
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def destroy(self, request, *args, **kwargs):
        cuisine = self.get_object()
        if cuisine.restaurants.exists():
            return Response(
                {"detail": "Diese Küche ist noch Restaurants zugeordnet und kann nicht gelöscht werden."},
                status=status.HTTP_409_CONFLICT,
            )
        return super().destroy(request, *args, **kwargs)


class ManagedCategoryViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet):
    """Menügänge umbenennen und sortieren. Neue Gänge gibt es nicht: Der Generator kennt vier feste Gänge."""

    serializer_class = ManagedCategorySerializer
    permission_classes = [IsAdminUser]
    pagination_class = None
    lookup_field = "code"
    queryset = MenuCategory.objects.all()
    http_method_names = ["get", "patch", "head", "options"]


class StatsView(APIView):
    """Kennzahlen für das Dashboard: Restaurant-Benutzer sehen ihre Restaurants, Admins alles."""

    permission_classes = [IsRestaurantStaff]

    @extend_schema(responses={200: None})
    def get(self, request):
        restaurants = owned_restaurants(request.user)
        if slug := request.query_params.get("restaurant"):
            restaurants = restaurants.filter(slug=slug)
        orders = Order.objects.filter(restaurant__in=restaurants)
        today = timezone.localdate()
        counted = orders.exclude(status=OrderStatus.CANCELLED)

        by_status = {s: 0 for s, _ in OrderStatus.choices}
        by_status.update({r["status"]: r["n"] for r in orders.values("status").annotate(n=Count("id"))})
        data = {
            "orders_total": orders.count(),
            "orders_open": orders.filter(status__in=OPEN_STATUSES).count(),
            "orders_today": orders.filter(created_at__date=today).count(),
            "revenue_total": f"{counted.aggregate(s=Sum('total'))['s'] or 0:.2f}",
            "revenue_today": f"{counted.filter(created_at__date=today).aggregate(s=Sum('total'))['s'] or 0:.2f}",
            "orders_by_status": by_status,
            "restaurants": restaurants.count(),
            "menu_items": MenuItem.objects.filter(restaurant__in=restaurants).count(),
        }
        if is_admin(request.user):
            data["users_by_role"] = {r["role"]: r["n"] for r in User.objects.values("role").annotate(n=Count("id"))}
            data["users_total"] = User.objects.count()
        return Response(data)
