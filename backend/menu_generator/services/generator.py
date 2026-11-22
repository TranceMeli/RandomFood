"""Regelbasierter Menügenerator.

Reine Python-Logik ohne Django-Request-Abhängigkeit: Die Funktionen arbeiten auf einfachen
Datenklassen (siehe `catalog.py`), Geldbeträge sind `Decimal`. Zufall ist über `rng` injizierbar,
damit Tests reproduzierbar bleiben.

Ablauf von `generate_menu`:
 1. Restaurants der gewählten Küche ermitteln (bei gesperrten Gängen nur das aktuelle Restaurant).
 2. Je Restaurant und Gang passende, verfügbare Gerichte filtern (Ernährung, Allergene, Ausschlüsse).
 3. Alle Kombinationen innerhalb des Budgets bilden und zufällig eine wählen.
 4. Nichts erfinden: gibt es keine, kommt eine Fehlerbeschreibung mit Vorschlägen zurück.
"""

import itertools
import random
from dataclasses import dataclass, field
from decimal import Decimal

from .catalog import Catalog, DishData

COURSE_LABELS = {
    "starter": "Vorspeise",
    "soup": "Suppe / Zwischengang",
    "main": "Hauptgang",
    "dessert": "Dessert",
}

COURSE_STRUCTURES: dict[int, list[str]] = {
    2: ["main", "dessert"],
    3: ["starter", "main", "dessert"],
    4: ["starter", "soup", "main", "dessert"],
}

DIET_MIN_RANK = {"all": 0, "vegetarian": 1, "vegan": 2}


@dataclass(frozen=True)
class GeneratorSettings:
    """Wünsche des Benutzers; `cuisine=None` heißt „Überrasch mich“."""

    cuisine: str | None
    diet: str
    course_count: int
    max_budget: Decimal
    excluded_allergens: frozenset[str] = frozenset()
    excluded_dishes: frozenset[int] = frozenset()


@dataclass(frozen=True)
class Slot:
    """Ein Gang des Menüs; `locked` schützt ihn vor dem Neuwürfeln."""

    course: str
    dish: DishData
    locked: bool = False


@dataclass(frozen=True)
class Menu:
    """Ein Menü aus genau einem Restaurant."""

    restaurant: str
    slots: tuple[Slot, ...]

    @property
    def total(self) -> Decimal:
        return sum((s.dish.price for s in self.slots), Decimal("0"))


@dataclass(frozen=True)
class Failure:
    """Kein passendes Menü: Grund, Erklärung und Änderungsvorschläge (statt etwas zu erfinden)."""

    reason: str  # no-restaurant | missing-course | budget | no-alternative
    message: str
    suggestions: list[str] = field(default_factory=list)


def course_structure(course_count: int) -> list[str]:
    """Gänge in Menü-Reihenfolge für 2, 3 oder 4 Gänge."""
    return list(COURSE_STRUCTURES[course_count])


def _money(value: Decimal) -> str:
    return f"{value:.2f}".replace(".", ",")


def dish_matches(dish: DishData, course: str, settings: GeneratorSettings) -> bool:
    """Ob das Gericht für diesen Gang unter den Einstellungen vorgeschlagen werden darf."""
    if not dish.available or not dish.orderable or dish.course != course:
        return False
    if dish.diet_rank < DIET_MIN_RANK[settings.diet]:
        return False
    if dish.id in settings.excluded_dishes:
        return False
    if settings.excluded_allergens:
        # Unvollständige Allergenangaben: Allergenfreiheit lässt sich nicht garantieren.
        if not dish.allergen_info_complete or dish.allergens & settings.excluded_allergens:
            return False
    return True


def validate_menu(menu: Menu, settings: GeneratorSettings) -> list[str]:
    """Prüft ein bestehendes Menü erneut (nach geänderten Einstellungen oder Gängen)."""
    issues = []
    for slot in menu.slots:
        if not slot.dish.available:
            issues.append(f"„{slot.dish.name}“ ist aktuell nicht verfügbar.")
        elif not dish_matches(slot.dish, slot.course, settings):
            issues.append(f"„{slot.dish.name}“ passt nicht mehr zu deinen Einstellungen.")
    if menu.total > settings.max_budget:
        issues.append("Das Menü überschreitet dein Budget.")
    return issues


def generate_menu(
    settings: GeneratorSettings,
    catalog: Catalog,
    *,
    rng: random.Random | None = None,
    current: Menu | None = None,
) -> Menu | Failure:
    """Erzeugt ein Menü aus genau einem Restaurant. Gesperrte Gänge aus `current` bleiben erhalten."""
    rng = rng or random.Random()
    courses = course_structure(settings.course_count)
    locked = {s.course: s.dish for s in (current.slots if current else ()) if s.locked and s.course in courses}

    pool = [r for r in catalog.restaurants.values() if settings.cuisine is None or settings.cuisine in r.cuisines]
    if locked and current:
        pool = [r for r in pool if r.slug == current.restaurant]

    if not pool:
        return Failure(
            "no-restaurant",
            "Für diese Auswahl gibt es aktuell kein passendes Restaurant.",
            ["Wähle eine andere Küche.", "Probiere „Überrasch mich“ ohne Küchenauswahl."],
        )

    missing_course: str | None = None
    cheapest: Decimal | None = None
    pool = sorted(pool, key=lambda r: r.slug)  # deterministische Basis, dann mischen
    rng.shuffle(pool)

    for restaurant in pool:
        own = catalog.dishes_of(restaurant.slug)
        lists = [[locked[c]] if c in locked else [d for d in own if dish_matches(d, c, settings)] for c in courses]

        empty = next((i for i, lst in enumerate(lists) if not lst), None)
        if empty is not None:
            missing_course = missing_course or courses[empty]
            continue

        combos = list(itertools.product(*lists))
        totals = [sum((d.price for d in combo), Decimal("0")) for combo in combos]
        cheapest_here = min(totals)
        cheapest = cheapest_here if cheapest is None else min(cheapest, cheapest_here)

        feasible = [c for c, t in zip(combos, totals) if t <= settings.max_budget]
        if not feasible:
            continue

        # Beim Neu-Generieren möglichst eine andere Kombination als die aktuelle wählen.
        if current and len(feasible) > 1:
            current_ids = [s.dish.id for s in current.slots]
            different = [c for c in feasible if [d.id for d in c] != current_ids]
            feasible = different or feasible

        chosen = rng.choice(feasible)
        slots = tuple(Slot(course, dish, course in locked) for course, dish in zip(courses, chosen))
        return Menu(restaurant.slug, slots)

    if cheapest is not None:
        needed = int(cheapest.to_integral_value(rounding="ROUND_CEILING"))
        return Failure(
            "budget",
            f"Mit {settings.max_budget.normalize():f} € pro Person lässt sich kein vollständiges Menü "
            f"zusammenstellen. Das günstigste passende Menü kostet {_money(cheapest)} €.",
            [
                f"Erhöhe das Budget auf mindestens {needed} €.",
                "Wähle weniger Gänge.",
                "Entferne Einschränkungen bei Allergenen oder ausgeschlossenen Gerichten.",
            ],
        )

    return Failure(
        "missing-course",
        f"Mit diesen Einstellungen gibt es keinen verfügbaren Gang „{COURSE_LABELS[missing_course or 'main']}“.",
        [
            "Lockere die Ernährungsform oder die Allergen-Einschränkungen.",
            "Wähle eine andere Küche oder weniger Gänge.",
        ],
    )


def swap_course(
    menu: Menu,
    course: str,
    settings: GeneratorSettings,
    catalog: Catalog,
    *,
    rng: random.Random | None = None,
) -> Menu | Failure:
    """Tauscht genau einen Gang aus; alle anderen Gänge bleiben unverändert."""
    rng = rng or random.Random()
    slot = next((s for s in menu.slots if s.course == course), None)
    if slot is None:
        raise ValueError(f"Gang {course} ist nicht Teil des Menüs.")

    others = sum((s.dish.price for s in menu.slots if s.course != course), Decimal("0"))
    alternatives = [
        d
        for d in catalog.dishes_of(menu.restaurant)
        if d.id != slot.dish.id and dish_matches(d, course, settings) and others + d.price <= settings.max_budget
    ]
    if not alternatives:
        return Failure(
            "no-alternative",
            f"Für „{COURSE_LABELS[course]}“ gibt es in diesem Restaurant keine passende Alternative.",
            ["Erhöhe das Budget oder lockere die Einschränkungen.", "Generiere das gesamte Menü neu."],
        )

    dish = rng.choice(sorted(alternatives, key=lambda d: d.id))
    slots = tuple(Slot(s.course, dish, s.locked) if s.course == course else s for s in menu.slots)
    return Menu(menu.restaurant, slots)


def suggest_menus(catalog: Catalog, *, count: int = 3, budget: Decimal = Decimal("45"), rng: random.Random | None = None):
    """Zufällige Menüvorschläge aus unterschiedlichen Küchen (für die Startseite)."""
    rng = rng or random.Random()
    cuisines = sorted({c for r in catalog.restaurants.values() for c in r.cuisines})
    rng.shuffle(cuisines)
    results = []
    seen_restaurants: set[str] = set()
    for cuisine in cuisines:
        settings = GeneratorSettings(cuisine=cuisine, diet="all", course_count=3, max_budget=budget)
        menu = generate_menu(settings, catalog, rng=rng)
        # Ein Restaurant kann mehrere Küchen haben; Vorschläge sollen abwechslungsreich bleiben.
        if isinstance(menu, Menu) and menu.restaurant not in seen_restaurants:
            seen_restaurants.add(menu.restaurant)
            results.append((cuisine, menu))
        if len(results) == count:
            break
    return results
