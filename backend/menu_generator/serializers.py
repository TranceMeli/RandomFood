from decimal import Decimal

from rest_framework import serializers

from catalog.models import Allergen, Cuisine, MenuItem
from catalog.serializers import MenuItemSerializer

from .models import SavedMenu
from .services.catalog import Catalog
from .services.generator import COURSE_STRUCTURES, GeneratorSettings, Menu, Slot

COURSES = ["starter", "soup", "main", "dessert"]


class SettingsSerializer(serializers.Serializer):
    cuisine = serializers.SlugField(allow_null=True, required=False, default=None)
    diet = serializers.ChoiceField(choices=["all", "vegetarian", "vegan"], default="all")
    course_count = serializers.ChoiceField(choices=sorted(COURSE_STRUCTURES), default=3)
    max_budget = serializers.DecimalField(max_digits=6, decimal_places=2, min_value=Decimal("1"), max_value=Decimal("500"))
    excluded_allergens = serializers.ListField(child=serializers.SlugField(), default=list, max_length=20)
    excluded_dishes = serializers.ListField(child=serializers.IntegerField(min_value=1), default=list, max_length=200)

    def validate_cuisine(self, value):
        if value is not None and not Cuisine.objects.filter(slug=value).exists():
            raise serializers.ValidationError("Unbekannte Küche.")
        return value

    def validate_excluded_allergens(self, value):
        unknown = set(value) - set(Allergen.objects.values_list("code", flat=True))
        if unknown:
            raise serializers.ValidationError(f"Unbekannte Allergene: {', '.join(sorted(unknown))}.")
        return value

    def validate_course_count(self, value):
        return int(value)



class SlotSerializer(serializers.Serializer):
    course = serializers.ChoiceField(choices=COURSES)
    dish = serializers.IntegerField(min_value=1)
    locked = serializers.BooleanField(default=False)


class MenuStateSerializer(serializers.Serializer):
    """Ein vom Client geschicktes Menü. Es wird nie ungeprüft übernommen, sondern gegen den Katalog aufgelöst."""

    restaurant = serializers.SlugField()
    slots = SlotSerializer(many=True, allow_empty=False, max_length=4)



def to_settings(d: dict) -> GeneratorSettings:
    """Wandelt bereits validierte Einstellungen in die Datenklasse des Generators um."""
    return GeneratorSettings(
        cuisine=d["cuisine"],
        diet=d["diet"],
        course_count=d["course_count"],
        max_budget=d["max_budget"],
        excluded_allergens=frozenset(d["excluded_allergens"]),
        excluded_dishes=frozenset(d["excluded_dishes"]),
    )


def resolve_menu(data: dict, catalog: Catalog) -> Menu:
    """Löst ein vom Client geschicktes Menü gegen den Katalog auf; ungültige Gerichte werden abgelehnt, Preise nie übernommen."""
    if data["restaurant"] not in catalog.restaurants:
        raise serializers.ValidationError({"restaurant": "Unbekanntes Restaurant."})
    slots = []
    seen = set()
    for raw in data["slots"]:
        dish = catalog.dish(raw["dish"])
        if dish is None or dish.restaurant != data["restaurant"]:
            raise serializers.ValidationError({"slots": f"Gericht {raw['dish']} gehört nicht zu diesem Restaurant."})
        if dish.course != raw["course"]:
            raise serializers.ValidationError({"slots": f"Gericht {dish.id} ist kein {raw['course']}."})
        if raw["course"] in seen:
            raise serializers.ValidationError({"slots": "Jeder Gang darf nur einmal vorkommen."})
        seen.add(raw["course"])
        slots.append(Slot(raw["course"], dish, raw["locked"]))
    if tuple(s.course for s in slots) not in {tuple(v) for v in COURSE_STRUCTURES.values()}:
        raise serializers.ValidationError({"slots": "Ungültige Menüstruktur."})
    return Menu(data["restaurant"], tuple(slots))


class StatelessRequestSerializer(serializers.Serializer):
    settings = SettingsSerializer()
    menu = MenuStateSerializer(required=False, allow_null=True, default=None)


class SwapRequestSerializer(serializers.Serializer):
    settings = SettingsSerializer()
    menu = MenuStateSerializer()
    course = serializers.ChoiceField(choices=COURSES)


def menu_payload(menu: Menu, issues: list[str] | None = None) -> dict:
    """Antwortformat: Menü mit vollständigen Gerichtsdaten, Gesamtpreis und Hinweisen."""
    items = {
        i.pk: i
        for i in MenuItem.objects.filter(pk__in=[s.dish.id for s in menu.slots])
        .select_related("restaurant", "category", "dietary_type")
        .prefetch_related("allergens", "option_groups__options")
    }
    return {
        "restaurant": menu.restaurant,
        "total": f"{menu.total:.2f}",
        "slots": [
            {"course": s.course, "locked": s.locked, "dish": MenuItemSerializer(items[s.dish.id]).data}
            for s in menu.slots
        ],
        "issues": issues or [],
    }


class SavedMenuItemSerializer(serializers.Serializer):
    course = serializers.CharField()
    name = serializers.CharField()
    price = serializers.DecimalField(max_digits=7, decimal_places=2)
    dish = serializers.IntegerField(source="menu_item_id", allow_null=True)


class SavedMenuSerializer(serializers.ModelSerializer):
    restaurant = serializers.SlugRelatedField(source="menu.restaurant", slug_field="slug", read_only=True)
    total = serializers.DecimalField(source="menu.total_price", max_digits=8, decimal_places=2, read_only=True)
    items = SavedMenuItemSerializer(source="menu.items", many=True, read_only=True)

    class Meta:
        model = SavedMenu
        fields = ["id", "name", "created_at", "restaurant", "total", "items"]
