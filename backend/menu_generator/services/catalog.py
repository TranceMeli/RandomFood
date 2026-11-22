"""Lädt den Katalog einmalig als einfache Datenklassen, damit der Generator ohne ORM auskommt."""

from dataclasses import dataclass, field
from decimal import Decimal

from catalog.models import MenuItem
from restaurants.models import Restaurant


@dataclass(frozen=True)
class DishData:
    """Ein Gericht, wie der Generator es braucht: ohne ORM, mit dem Menüpreis (Grundpreis plus Standardoptionen)."""

    id: int
    restaurant: str
    course: str
    name: str
    price: Decimal
    diet_rank: int
    available: bool
    allergens: frozenset[str]
    allergen_info_complete: bool
    # False, wenn eine Pflichtgruppe keine Standardoption hat: Dann lässt sich das Gericht nicht
    # ohne Auswahl in ein Menü legen und wird vom Generator nicht vorgeschlagen.
    orderable: bool = True


@dataclass(frozen=True)
class RestaurantData:
    """Ein aktives Restaurant mit seinen Küchen."""

    slug: str
    cuisines: frozenset[str]


@dataclass
class Catalog:
    """Momentaufnahme aller bestellbaren Restaurants und Gerichte; wird pro Anfrage einmal geladen."""

    restaurants: dict[str, RestaurantData]
    dishes: list[DishData]
    _by_id: dict[int, DishData] = field(init=False, repr=False)
    _by_restaurant: dict[str, list[DishData]] = field(init=False, repr=False)

    def __post_init__(self):
        self._by_id = {d.id: d for d in self.dishes}
        self._by_restaurant = {}
        for d in self.dishes:
            self._by_restaurant.setdefault(d.restaurant, []).append(d)

    def dish(self, dish_id: int) -> DishData | None:
        return self._by_id.get(dish_id)

    def dishes_of(self, restaurant: str) -> list[DishData]:
        return self._by_restaurant.get(restaurant, [])


def default_choices(item: MenuItem) -> list[tuple]:
    """Standardoptionen der Pflichtgruppen eines Gerichts als (Gruppe, Option).

    Ist für eine Pflichtgruppe nicht genug Vorauswahl hinterlegt, kommt `[None]` zurück.
    Menüs enthalten Gerichte immer mit ihrer Standardauswahl.
    """
    picks: list[tuple] = []
    for group in item.option_groups.all():
        if group.min_select < 1:
            continue
        defaults = [o for o in group.options.all() if o.is_default][: group.min_select]
        if len(defaults) < group.min_select:
            return [None]
        picks.extend((group, o) for o in defaults)
    return picks


def load_catalog() -> Catalog:
    """Aktive Restaurants und deren Gerichte in drei Abfragen."""
    restaurants = {
        r.slug: RestaurantData(r.slug, frozenset(c.slug for c in r.cuisines.all()))
        for r in Restaurant.objects.filter(is_active=True).prefetch_related("cuisines")
    }
    items = (
        MenuItem.objects.filter(restaurant__is_active=True)
        .select_related("restaurant", "category", "dietary_type")
        .prefetch_related("allergens", "option_groups__options")
    )
    dishes = []
    for i in items:
        picks = default_choices(i)
        orderable = picks != [None]
        surcharge = sum((o.price for _, o in picks), Decimal("0")) if orderable else Decimal("0")
        dishes.append(
            DishData(
                id=i.pk,
                restaurant=i.restaurant.slug,
                course=i.category.code,
                name=i.name,
                # Menüpreis = Grundpreis plus Aufschläge der Standardoptionen (die Verwaltung erzwingt 0 €).
                price=i.price + surcharge,
                diet_rank=i.dietary_type.rank,
                available=i.is_available,
                allergens=frozenset(a.code for a in i.allergens.all()),
                allergen_info_complete=i.allergen_info_complete,
                orderable=orderable,
            )
        )
    return Catalog(restaurants, dishes)
