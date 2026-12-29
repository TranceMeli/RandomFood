from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils.text import slugify
from rest_framework import serializers

from accounts.models import UserRole
from catalog.models import Allergen, Cuisine, DietaryType, MenuCategory, MenuItem, OptionGroup, ProductOption
from restaurants.models import OpeningHours, Restaurant, RestaurantCuisine

from .permissions import is_admin, owned_restaurants

User = get_user_model()


_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue"})


def german_slug(text: str) -> str:
    """Wie `slugify`, aber mit deutscher Transliteration (Käse → kaese statt kse)."""
    return slugify(text.translate(_UMLAUTS))


def unique_slug(queryset, base: str, field: str = "slug", max_length: int = 50) -> str:
    """german_slug + Zähler, bis der Slug im Queryset frei ist."""
    root = (german_slug(base) or "eintrag")[:max_length]
    slug, n = root, 2
    while queryset.filter(**{field: slug}).exists():
        suffix = f"-{n}"
        slug = f"{root[: max_length - len(suffix)]}{suffix}"
        n += 1
    return slug


class OptionInputSerializer(serializers.Serializer):
    id = serializers.SlugField(read_only=True, source="code")
    name = serializers.CharField(max_length=80)
    price = serializers.DecimalField(max_digits=6, decimal_places=2, min_value=Decimal("0"), max_value=Decimal("99"))
    is_default = serializers.BooleanField(default=False)


class OptionGroupInputSerializer(serializers.Serializer):
    """Auswahlgruppe: `min_select` ≥ 1 macht sie zur Pflichtauswahl, `max_select` = 1 zur Einzelauswahl."""

    id = serializers.IntegerField(read_only=True)
    name = serializers.CharField(max_length=60)
    min_select = serializers.IntegerField(min_value=0, max_value=5, default=0)
    max_select = serializers.IntegerField(min_value=1, max_value=10, default=1)
    options = OptionInputSerializer(many=True, allow_empty=False, max_length=20)

    def validate(self, attrs):
        # Bei PATCH (partial) setzt DRF in verschachtelten Serializern keine Standardwerte; daher hier explizit.
        min_select, max_select, options = attrs.setdefault("min_select", 0), attrs.setdefault("max_select", 1), attrs["options"]
        for o in options:
            o.setdefault("is_default", False)
        if max_select < min_select:
            raise serializers.ValidationError("Die Höchstzahl darf nicht unter der Mindestzahl liegen.")
        if len(options) < min_select:
            raise serializers.ValidationError("Es gibt weniger Optionen als verlangt werden.")
        names = [o["name"].strip().lower() for o in options]
        if len(set(names)) != len(names):
            raise serializers.ValidationError("Optionen einer Gruppe brauchen eindeutige Namen.")
        defaults = [o for o in options if o["is_default"]]
        if min_select >= 1:
            # Menüs aus dem Generator enthalten Gerichte mit der Standardauswahl, daher muss sie existieren und gratis sein.
            if len(defaults) != min_select:
                raise serializers.ValidationError(f"Bei einer Pflichtgruppe müssen genau {min_select} Standardoption(en) markiert sein.")
            if any(o["price"] > 0 for o in defaults):
                raise serializers.ValidationError("Die Standardoption einer Pflichtgruppe darf nichts kosten; Aufpreise gehören auf die anderen Optionen.")
        else:
            for o in options:
                o["is_default"] = False
        return attrs


class ManagedMenuItemSerializer(serializers.ModelSerializer):
    restaurant = serializers.SlugRelatedField(slug_field="slug", queryset=Restaurant.objects.all())
    course = serializers.SlugRelatedField(source="category", slug_field="code", queryset=MenuCategory.objects.all())
    diet = serializers.SlugRelatedField(source="dietary_type", slug_field="code", queryset=DietaryType.objects.all())
    allergens = serializers.SlugRelatedField(slug_field="code", many=True, queryset=Allergen.objects.all(), required=False)
    price = serializers.DecimalField(max_digits=7, decimal_places=2, min_value=Decimal("0.01"), max_value=Decimal("999"))
    option_groups = OptionGroupInputSerializer(many=True, required=False, max_length=6)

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
            "is_available",
            "is_popular",
            "option_groups",
        ]
        read_only_fields = ["id"]

    def validate_restaurant(self, value: Restaurant) -> Restaurant:
        request = self.context["request"]
        if self.instance is not None:
            if value != self.instance.restaurant:
                raise serializers.ValidationError("Ein Gericht kann nicht in ein anderes Restaurant verschoben werden.")
            return value
        if not owned_restaurants(request.user).filter(pk=value.pk).exists():
            raise serializers.ValidationError("Du darfst für dieses Restaurant keine Gerichte anlegen.")
        return value

    def validate_option_groups(self, value):
        names = [g["name"].strip().lower() for g in value]
        if len(set(names)) != len(names):
            raise serializers.ValidationError("Gruppen eines Gerichts brauchen eindeutige Namen.")
        return value

    @transaction.atomic
    def create(self, validated_data):
        groups = validated_data.pop("option_groups", [])
        allergens = validated_data.pop("allergens", [])
        restaurant = validated_data["restaurant"]
        validated_data["slug"] = unique_slug(MenuItem.objects.filter(restaurant=restaurant), validated_data["name"], max_length=140)
        item = MenuItem.objects.create(**validated_data)
        item.allergens.set(allergens)
        self._replace_groups(item, groups)
        return item

    @transaction.atomic
    def update(self, instance, validated_data):
        groups = validated_data.pop("option_groups", None)
        allergens = validated_data.pop("allergens", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if allergens is not None:
            instance.allergens.set(allergens)
        if groups is not None:
            self._replace_groups(instance, groups)
        return instance

    @staticmethod
    def _replace_groups(item: MenuItem, groups: list[dict]) -> None:
        item.option_groups.all().delete()  # Kaskade entfernt auch die Optionen
        used: set[str] = set()
        for g_index, g in enumerate(groups):
            group = OptionGroup.objects.create(
                menu_item=item, name=g["name"], min_select=g["min_select"], max_select=g["max_select"], sort_order=g_index
            )
            for o_index, opt in enumerate(g["options"]):
                # Codes sind innerhalb eines Gerichts eindeutig (gruppenübergreifend).
                base = (german_slug(opt["name"]) or "option")[:45]
                code, n = base, 2
                while code in used:
                    code, n = f"{base}-{n}", n + 1
                used.add(code)
                ProductOption.objects.create(
                    menu_item=item, group=group, code=code, name=opt["name"], price=opt["price"],
                    is_default=opt["is_default"], sort_order=o_index,
                )


class HoursEntrySerializer(serializers.Serializer):
    weekday = serializers.IntegerField(min_value=0, max_value=6)
    opens = serializers.TimeField(allow_null=True)
    closes = serializers.TimeField(allow_null=True)

    def validate(self, attrs):
        opens, closes = attrs["opens"], attrs["closes"]
        if (opens is None) != (closes is None):
            raise serializers.ValidationError("Öffnungs- und Schließzeit gehören zusammen (oder beide leer für Ruhetag).")
        if opens is not None and closes <= opens:
            raise serializers.ValidationError("Die Schließzeit muss nach der Öffnungszeit liegen.")
        return attrs


class ManagedRestaurantSerializer(serializers.ModelSerializer):
    id = serializers.CharField(source="slug", read_only=True)
    cuisines = serializers.SlugRelatedField(slug_field="slug", many=True, queryset=Cuisine.objects.all(), required=False)
    owner = serializers.PrimaryKeyRelatedField(queryset=User.objects.filter(role=UserRole.RESTAURANT), allow_null=True, required=False)
    owner_name = serializers.CharField(source="owner.username", read_only=True, default=None)
    hours = serializers.SerializerMethodField()
    rating = serializers.FloatField(read_only=True)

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
            "cuisines",
            "owner",
            "owner_name",
            "rating",
            "review_count",
            "delivery_fee",
            "min_order",
            "eta_min",
            "eta_max",
            "is_active",
            "hours",
        ]
        read_only_fields = ["rating", "review_count"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        # Besitzer dürfen Betriebsdaten ändern, aber weder Eigentümer noch Küchen zuweisen.
        if request is not None and not is_admin(request.user):
            self.fields["owner"].read_only = True
            self.fields["cuisines"].read_only = True

    def validate(self, attrs):
        eta_min = attrs.get("eta_min", getattr(self.instance, "eta_min", 0))
        eta_max = attrs.get("eta_max", getattr(self.instance, "eta_max", 0))
        if eta_max < eta_min:
            raise serializers.ValidationError({"eta_max": "Die maximale Lieferzeit darf nicht unter der minimalen liegen."})
        for field in ("delivery_fee", "min_order"):
            if attrs.get(field) is not None and attrs[field] < 0:
                raise serializers.ValidationError({field: "Der Betrag darf nicht negativ sein."})
        return attrs

    def get_hours(self, obj: Restaurant) -> list[dict]:
        by_day = {h.weekday: h for h in obj.opening_hours.all()}
        return [
            {
                "weekday": d,
                "opens": f"{by_day[d].opens:%H:%M}" if d in by_day and by_day[d].opens else None,
                "closes": f"{by_day[d].closes:%H:%M}" if d in by_day and by_day[d].closes else None,
            }
            for d in range(7)
        ]

    @transaction.atomic
    def create(self, validated_data):
        cuisines = validated_data.pop("cuisines", [])
        validated_data["slug"] = unique_slug(Restaurant.objects.all(), validated_data["name"])
        restaurant = Restaurant.objects.create(**validated_data)
        self._set_cuisines(restaurant, cuisines)
        return restaurant

    @transaction.atomic
    def update(self, instance, validated_data):
        cuisines = validated_data.pop("cuisines", None)
        restaurant = super().update(instance, validated_data)
        if cuisines is not None:
            self._set_cuisines(restaurant, cuisines)
        return restaurant

    @staticmethod
    def _set_cuisines(restaurant: Restaurant, cuisines: list[Cuisine]) -> None:
        RestaurantCuisine.objects.filter(restaurant=restaurant).exclude(cuisine__in=cuisines).delete()
        for cuisine in cuisines:
            RestaurantCuisine.objects.get_or_create(restaurant=restaurant, cuisine=cuisine)


def save_hours(restaurant: Restaurant, entries: list[dict]) -> None:
    """Ersetzt alle Öffnungszeiten des Restaurants durch `entries` (ein Eintrag je Wochentag)."""
    OpeningHours.objects.filter(restaurant=restaurant).delete()
    OpeningHours.objects.bulk_create(
        OpeningHours(restaurant=restaurant, weekday=e["weekday"], opens=e["opens"], closes=e["closes"]) for e in entries
    )


class ManagedUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", "role", "is_active", "date_joined"]
        read_only_fields = ["id", "username", "email", "first_name", "last_name", "date_joined"]

    def validate(self, attrs):
        request = self.context["request"]
        if self.instance is not None and self.instance.pk == request.user.pk:
            raise serializers.ValidationError("Du kannst dein eigenes Konto hier nicht ändern.")
        return attrs


class ManagedCuisineSerializer(serializers.ModelSerializer):
    id = serializers.CharField(source="slug", read_only=True)

    class Meta:
        model = Cuisine
        fields = ["id", "name", "emoji", "hue", "sort_order"]

    def validate_hue(self, value):
        if not 0 <= value <= 360:
            raise serializers.ValidationError("Der Farbton muss zwischen 0 und 360 liegen.")
        return value

    def create(self, validated_data):
        validated_data["slug"] = unique_slug(Cuisine.objects.all(), validated_data["name"])
        return super().create(validated_data)


class ManagedCategorySerializer(serializers.ModelSerializer):
    id = serializers.CharField(source="code", read_only=True)

    class Meta:
        model = MenuCategory
        fields = ["id", "name", "sort_order"]
