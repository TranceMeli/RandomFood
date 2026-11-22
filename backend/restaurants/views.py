from django.db.models import Q
from rest_framework import permissions, viewsets

from .models import Restaurant
from .serializers import RestaurantSerializer

ORDERINGS = {
    "rating": ("-rating", "name"),
    "eta": ("eta_min", "name"),
    "fee": ("delivery_fee", "name"),
}


class RestaurantViewSet(viewsets.ReadOnlyModelViewSet):
    """Öffentliche Restaurantliste. Filter: cuisine, q (Name, Küche, Gericht), ordering=rating|eta|fee."""

    serializer_class = RestaurantSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None
    lookup_field = "slug"

    def get_queryset(self):
        qs = Restaurant.objects.filter(is_active=True).prefetch_related("cuisines", "opening_hours")
        p = self.request.query_params
        if cuisine := p.get("cuisine"):
            qs = qs.filter(cuisines__slug=cuisine)
        if q := p.get("q", "").strip():
            qs = qs.filter(
                Q(name__icontains=q)
                | Q(description__icontains=q)
                | Q(cuisines__name__icontains=q)
                | Q(menu_items__name__icontains=q)
            ).distinct()
        return qs.order_by(*ORDERINGS.get(p.get("ordering", ""), ORDERINGS["rating"]))
