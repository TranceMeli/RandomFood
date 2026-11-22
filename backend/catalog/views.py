from rest_framework import permissions, viewsets

from .models import Allergen, Cuisine, MenuItem
from .serializers import AllergenSerializer, CuisineSerializer, MenuItemSerializer


class CuisineViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Cuisine.objects.all()
    serializer_class = CuisineSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None
    lookup_field = "slug"


class AllergenViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Allergen.objects.all()
    serializer_class = AllergenSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None
    lookup_field = "code"


class MenuItemViewSet(viewsets.ReadOnlyModelViewSet):
    """Öffentliche Speisekarten. Filter: restaurant, course, diet, available, popular."""

    serializer_class = MenuItemSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None

    def get_queryset(self):
        qs = (
            MenuItem.objects.filter(restaurant__is_active=True)
            .select_related("restaurant", "category", "dietary_type")
            .prefetch_related("allergens", "option_groups__options")
        )
        p = self.request.query_params
        if restaurant := p.get("restaurant"):
            qs = qs.filter(restaurant__slug=restaurant)
        if course := p.get("course"):
            qs = qs.filter(category__code=course)
        if diet := p.get("diet"):
            qs = qs.filter(dietary_type__code=diet)
        if p.get("available") in {"1", "true"}:
            qs = qs.filter(is_available=True)
        if p.get("popular") in {"1", "true"}:
            qs = qs.filter(is_popular=True)
        return qs
