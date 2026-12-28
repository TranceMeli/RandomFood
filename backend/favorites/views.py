from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.models import MenuItem

from .models import Favorite

MAX_FAVORITES = 500


def _ids(user) -> list[int]:
    return list(Favorite.objects.filter(user=user).values_list("menu_item_id", flat=True))


class FavoritesView(APIView):
    """Favorisierte Gerichte des angemeldeten Benutzers (als Liste von Gericht-IDs)."""

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses=inline_serializer("FavoriteIds", {"dishes": serializers.ListField(child=serializers.IntegerField())}))
    def get(self, request):
        return Response({"dishes": _ids(request.user)})

    @extend_schema(request=inline_serializer("FavoriteAdd", {"dish": serializers.IntegerField()}), responses={201: None})
    def post(self, request):
        dish = serializers.IntegerField(min_value=1).run_validation(request.data.get("dish"))
        item = MenuItem.objects.filter(pk=dish, restaurant__is_active=True).first()
        if item is None:
            raise serializers.ValidationError({"dish": "Unbekanntes Gericht."})
        if Favorite.objects.filter(user=request.user).count() >= MAX_FAVORITES:
            raise serializers.ValidationError({"detail": f"Du kannst höchstens {MAX_FAVORITES} Favoriten speichern."})
        _, created = Favorite.objects.get_or_create(user=request.user, menu_item=item)
        return Response({"dishes": _ids(request.user)}, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class FavoriteDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses={204: None})
    def delete(self, request, dish_id: int):
        Favorite.objects.filter(user=request.user, menu_item_id=dish_id).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class FavoritesSyncView(APIView):
    """Übernimmt lokal gemerkte Favoriten nach dem Login. Unbekannte IDs werden ignoriert."""

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        request=inline_serializer("FavoriteSync", {"dishes": serializers.ListField(child=serializers.IntegerField())}),
        responses=inline_serializer("FavoriteIds", {"dishes": serializers.ListField(child=serializers.IntegerField())}),
    )
    def post(self, request):
        raw = request.data.get("dishes", [])
        if not isinstance(raw, list) or len(raw) > MAX_FAVORITES:
            raise serializers.ValidationError({"dishes": "Ungültige Liste."})
        wanted = {int(i) for i in raw if isinstance(i, int) or (isinstance(i, str) and i.isdigit())}
        existing = set(_ids(request.user))
        room = MAX_FAVORITES - len(existing)
        new = [
            i
            for i in MenuItem.objects.filter(pk__in=wanted - existing, restaurant__is_active=True).values_list("pk", flat=True)
        ][: max(room, 0)]
        Favorite.objects.bulk_create([Favorite(user=request.user, menu_item_id=i) for i in new], ignore_conflicts=True)
        return Response({"dishes": _ids(request.user)})
