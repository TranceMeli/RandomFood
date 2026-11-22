from rest_framework import serializers

from .models import Allergen, Cuisine, MenuItem, OptionGroup, ProductOption


class CuisineSerializer(serializers.ModelSerializer):
    id = serializers.CharField(source="slug", read_only=True)

    class Meta:
        model = Cuisine
        fields = ["id", "name", "emoji", "hue"]


class AllergenSerializer(serializers.ModelSerializer):
    id = serializers.CharField(source="code", read_only=True)

    class Meta:
        model = Allergen
        fields = ["id", "name"]


class ProductOptionSerializer(serializers.ModelSerializer):
    id = serializers.CharField(source="code", read_only=True)

    class Meta:
        model = ProductOption
        fields = ["id", "name", "price", "is_default"]


class OptionGroupSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(read_only=True)
    required = serializers.BooleanField(read_only=True)
    options = ProductOptionSerializer(many=True, read_only=True)

    class Meta:
        model = OptionGroup
        fields = ["id", "name", "required", "min_select", "max_select", "options"]


class MenuItemSerializer(serializers.ModelSerializer):
    restaurant = serializers.SlugRelatedField(slug_field="slug", read_only=True)
    course = serializers.SlugRelatedField(source="category", slug_field="code", read_only=True)
    diet = serializers.SlugRelatedField(source="dietary_type", slug_field="code", read_only=True)
    allergens = serializers.SlugRelatedField(slug_field="code", many=True, read_only=True)
    available = serializers.BooleanField(source="is_available", read_only=True)
    popular = serializers.BooleanField(source="is_popular", read_only=True)
    option_groups = OptionGroupSerializer(many=True, read_only=True)

    class Meta:
        model = MenuItem
        fields = [
            "id",
            "restaurant",
            "name",
            "description",
            "price",
            "course",
            "diet",
            "allergens",
            "allergen_info_complete",
            "available",
            "popular",
            "option_groups",
        ]
