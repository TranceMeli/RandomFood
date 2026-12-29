from rest_framework import serializers

from .models import Restaurant
from .services import group_opening_hours, opening_status


class RestaurantSerializer(serializers.ModelSerializer):
    id = serializers.CharField(source="slug", read_only=True)
    cuisine_ids = serializers.SerializerMethodField()
    hours = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    rating = serializers.FloatField(read_only=True)
    latitude = serializers.FloatField(read_only=True)
    longitude = serializers.FloatField(read_only=True)

    class Meta:
        model = Restaurant
        fields = [
            "id",
            "name",
            "description",
            "address",
            "phone",
            "latitude",
            "longitude",
            "cuisine_ids",
            "rating",
            "review_count",
            "delivery_fee",
            "min_order",
            "eta_min",
            "eta_max",
            "hours",
            "status",
            "hue",
            "emoji",
        ]

    def get_cuisine_ids(self, obj: Restaurant) -> list[str]:
        # Nutzt den Prefetch aus dem ViewSet, vermeidet N+1-Abfragen.
        return [c.slug for c in obj.cuisines.all()]

    def get_hours(self, obj: Restaurant) -> list[dict[str, str]]:
        return group_opening_hours(obj.opening_hours.all())

    def get_status(self, obj: Restaurant) -> dict:
        """Öffnungsstatus zum Abfragezeitpunkt (nutzt den Prefetch der Öffnungszeiten)."""
        return opening_status(obj)
