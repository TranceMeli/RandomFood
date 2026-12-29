"""Befüllt die Datenbank mit Demo-Daten (Küchen, Restaurants, Gerichte, Demo-Benutzer).

Alle Inhalte sind frei erfundene Testdaten. Der Befehl ist idempotent: mehrfaches Ausführen
aktualisiert vorhandene Zeilen, statt Duplikate zu erzeugen.

    python manage.py seed_demo
"""

import json
import os
from datetime import time
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import UserRole
from catalog.models import Allergen, Cuisine, DietaryType, MenuCategory, MenuItem, OptionGroup, ProductOption
from restaurants.models import OpeningHours, Restaurant, RestaurantCuisine

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "demo_catalog.json"

ALLERGENS = {
    "gluten": "Gluten",
    "milk": "Milch",
    "egg": "Ei",
    "nuts": "Nüsse",
    "fish": "Fisch",
    "shellfish": "Schalentiere",
    "soy": "Soja",
    "sesame": "Sesam",
    "celery": "Sellerie",
}
DIETS = [("omnivore", "Mit Fleisch / Fisch", 0), ("vegetarian", "Vegetarisch", 1), ("vegan", "Vegan", 2)]
CATEGORIES = [("starter", "Vorspeise"), ("soup", "Suppe / Zwischengang"), ("main", "Hauptgang"), ("dessert", "Dessert")]
DAYS = {"Mo": 0, "Di": 1, "Mi": 2, "Do": 3, "Fr": 4, "Sa": 5, "So": 6}


def parse_days(label: str) -> list[int]:
    """Wandelt „Mo – Do“ oder „Sa“ in Wochentage (0 = Montag) um."""
    parts = [p.strip() for p in label.replace("–", "-").split("-")]
    first = DAYS[parts[0]]
    last = DAYS[parts[-1]]
    return list(range(first, last + 1))


def parse_time(value: str) -> time:
    """Wandelt „11:00“ in eine Uhrzeit um."""
    hours, minutes = value.strip().split(":")
    return time(int(hours), int(minutes))


class Command(BaseCommand):
    help = "Legt Demo-Daten an (nur Testdaten)."

    @transaction.atomic
    def handle(self, *args, **options):
        if not FIXTURE.exists():
            raise CommandError(f"Fixture fehlt: {FIXTURE}")
        data = json.loads(FIXTURE.read_text(encoding="utf-8"))

        for code, name in ALLERGENS.items():
            Allergen.objects.update_or_create(code=code, defaults={"name": name})
        diets = {c: DietaryType.objects.update_or_create(code=c, defaults={"name": n, "rank": r})[0] for c, n, r in DIETS}
        categories = {
            c: MenuCategory.objects.update_or_create(code=c, defaults={"name": n, "sort_order": i})[0]
            for i, (c, n) in enumerate(CATEGORIES)
        }

        cuisines = {}
        for i, c in enumerate(data["cuisines"]):
            cuisines[c["id"]] = Cuisine.objects.update_or_create(
                slug=c["id"], defaults={"name": c["name"], "emoji": c["emoji"], "hue": c["hue"], "sort_order": i}
            )[0]

        restaurants = {}
        for r in data["restaurants"]:
            restaurant, _ = Restaurant.objects.update_or_create(
                slug=r["id"],
                defaults={
                    "name": r["name"],
                    "description": r["description"],
                    "address": r["address"],
                    "phone": r.get("phone", ""),
                    "latitude": r.get("latitude"),
                    "longitude": r.get("longitude"),
                    "rating": Decimal(str(r["rating"])),
                    "review_count": r["reviewCount"],
                    "delivery_fee": Decimal(str(r["deliveryFee"])),
                    "min_order": Decimal(str(r["minOrder"])),
                    "eta_min": r["etaMin"],
                    "eta_max": r["etaMax"],
                    "hue": r["hue"],
                    "emoji": r["emoji"],
                },
            )
            restaurants[r["id"]] = restaurant
            for cuisine_id in r["cuisineIds"]:
                RestaurantCuisine.objects.get_or_create(restaurant=restaurant, cuisine=cuisines[cuisine_id])
            for entry in r["hours"]:
                closed = entry["time"].strip().lower() == "ruhetag"
                opens, closes = (None, None) if closed else (parse_time(t) for t in entry["time"].split("–"))
                for weekday in parse_days(entry["days"]):
                    OpeningHours.objects.update_or_create(
                        restaurant=restaurant, weekday=weekday, defaults={"opens": opens, "closes": closes}
                    )

        for d in data["dishes"]:
            slug = d["id"].removeprefix(d["restaurantId"] + "-")
            item, _ = MenuItem.objects.update_or_create(
                restaurant=restaurants[d["restaurantId"]],
                slug=slug,
                defaults={
                    "name": d["name"],
                    "description": d["description"],
                    "price": Decimal(str(d["price"])),
                    "category": categories[d["course"]],
                    "dietary_type": diets[d["diet"]],
                    "is_available": d["available"],
                    "is_popular": bool(d.get("popular")),
                    # Die Demo-Allergene sind für die Testdaten vollständig hinterlegt.
                    "allergen_info_complete": True,
                },
            )
            item.allergens.set(Allergen.objects.filter(code__in=d["allergens"]))
            groups = d.get("optionGroups") or []
            for g_index, g in enumerate(groups):
                group, _ = OptionGroup.objects.update_or_create(
                    menu_item=item,
                    sort_order=g_index,
                    defaults={"name": g["name"], "min_select": g["minSelect"], "max_select": g["maxSelect"]},
                )
                for o_index, opt in enumerate(g["options"]):
                    ProductOption.objects.update_or_create(
                        menu_item=item,
                        code=opt["id"],
                        defaults={
                            "group": group,
                            "name": opt["name"],
                            "price": Decimal(str(opt["price"])),
                            "is_default": bool(opt.get("isDefault")),
                            "sort_order": o_index,
                        },
                    )
            item.option_groups.filter(sort_order__gte=len(groups)).delete()  # veraltete Gruppen entfernen
            wanted = [o["id"] for g in groups for o in g["options"]]
            item.options.exclude(code__in=wanted).delete()  # veraltete Optionen entfernen

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo-Daten: {len(cuisines)} Küchen, {len(restaurants)} Restaurants, {len(data['dishes'])} Gerichte."
            )
        )
        if settings.DEBUG:
            self._seed_users(restaurants)

    def _seed_users(self, restaurants):
        """Demo-Benutzer nur für die lokale Entwicklung (DEBUG). Passwort aus DEMO_PASSWORD."""
        User = get_user_model()
        password = os.environ.get("DEMO_PASSWORD", "demo-pass-1234")
        for username, email, role in [
            ("demo-kunde", "kunde@example.com", UserRole.CUSTOMER),
            ("demo-restaurant", "restaurant@example.com", UserRole.RESTAURANT),
        ]:
            user, created = User.objects.get_or_create(username=username, defaults={"email": email, "role": role})
            if created:
                user.set_password(password)
                user.save()
        owner = User.objects.get(username="demo-restaurant")
        Restaurant.objects.filter(pk=restaurants["bella-italia"].pk).update(owner=owner)
        self.stdout.write("Demo-Benutzer: demo-kunde, demo-restaurant (Passwort siehe README).")
