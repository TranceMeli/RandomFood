"""Serverseitige Preisberechnung.

Der Client schickt nur Gericht-IDs, gewählte Optionen, Anmerkungen und Mengen – nie Preise. Alle
Beträge werden hier aus der Datenbank berechnet (`Decimal`, keine Fließkommazahlen).
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from catalog.models import MenuItem, ProductOption
from menu_generator.services.catalog import default_choices
from menu_generator.services.generator import COURSE_STRUCTURES
from restaurants.models import Restaurant
from restaurants.services import opening_status, validate_schedule

ZERO = Decimal("0.00")
COURSE_ORDER = ["starter", "soup", "main", "dessert"]


class PricingError(Exception):
    """Der Warenkorb ist strukturell ungültig (unbekanntes Gericht, gemischte Restaurants, …)."""


class UnavailableError(PricingError):
    """Gerichte im Warenkorb sind inzwischen nicht mehr verfügbar (HTTP 409 beim Bestellen)."""

    def __init__(self, names: list[str]):
        self.names = names
        super().__init__(f"Nicht mehr verfügbar: {', '.join(names)}.")


@dataclass
class PricedLine:
    """Eine bepreiste Warenkorbposition; `unit_price` enthält die Aufschläge der gewählten Optionen."""

    kind: str  # "dish" | "menu"
    name: str
    unit_price: Decimal
    quantity: int
    available: bool = True
    menu_item_id: int | None = None
    note: str = ""
    options: list[dict] = field(default_factory=list)
    components: list[dict] = field(default_factory=list)

    @property
    def line_total(self) -> Decimal:
        return self.unit_price * self.quantity


@dataclass
class PricedCart:
    """Ergebnis von `price_cart`: Positionen, Summen und alles, was dem Bestellen im Weg steht (`issues`)."""

    restaurant: Restaurant | None
    lines: list[PricedLine]
    subtotal: Decimal
    delivery_fee: Decimal
    tip: Decimal
    total: Decimal
    min_order: Decimal
    min_order_missing: Decimal
    issues: list[str]
    status: dict = field(default_factory=dict)  # Öffnungsstatus: is_open, open_until, next_open
    schedule_error: str | None = None  # Grund, warum die Wunschzeit nicht passt (nur in der Vorschau)


def _load_items(lines: list[dict]) -> dict[int, MenuItem]:
    ids: set[int] = set()
    for line in lines:
        ids.update([line["dish"]] if line["type"] == "dish" else line["dishes"])
    items = (
        MenuItem.objects.filter(pk__in=ids)
        .select_related("restaurant", "category")
        .prefetch_related("option_groups__options")
    )
    found = {i.pk: i for i in items}
    missing = ids - found.keys()
    if missing:
        raise PricingError(f"Unbekannte Gerichte: {', '.join(str(m) for m in sorted(missing))}.")
    return found


def _option_snapshot(group_name: str, option: ProductOption) -> dict:
    return {"id": option.code, "group": group_name, "name": option.name, "price": f"{option.price:.2f}"}


def _dish_line(line: dict, items: dict[int, MenuItem]) -> PricedLine:
    item = items[line["dish"]]
    groups = list(item.option_groups.all())
    by_code = {o.code: (o, g) for g in groups for o in g.options.all()}
    codes = list(dict.fromkeys(line.get("options", [])))  # Duplikate entfernen, Reihenfolge behalten
    unknown = [c for c in codes if c not in by_code]
    if unknown:
        raise PricingError(f"Unbekannte Option für „{item.name}“: {', '.join(unknown)}.")

    chosen = [(by_code[c][1], by_code[c][0]) for c in codes]
    for group in groups:
        count = sum(1 for g, _ in chosen if g.pk == group.pk)
        if count < group.min_select:
            raise PricingError(f"Bitte wähle bei „{item.name}“ eine Option für „{group.name}“.")
        if count > group.max_select:
            raise PricingError(f"Bei „{item.name}“ sind für „{group.name}“ höchstens {group.max_select} Optionen möglich.")

    return PricedLine(
        kind="dish",
        name=item.name,
        unit_price=item.price + sum((o.price for _, o in chosen), ZERO),
        quantity=line["quantity"],
        available=item.is_available,
        menu_item_id=item.pk,
        note=line.get("note", "").strip(),
        options=[_option_snapshot(g.name, o) for g, o in chosen],
    )


def _menu_line(line: dict, items: dict[int, MenuItem]) -> PricedLine:
    dishes = sorted((items[i] for i in line["dishes"]), key=lambda d: COURSE_ORDER.index(d.category.code))
    courses = [d.category.code for d in dishes]
    if courses not in COURSE_STRUCTURES.values():
        raise PricingError("Ein Menü braucht eine gültige Gangfolge (2, 3 oder 4 Gänge, jeder Gang einmal).")

    components, total = [], ZERO
    for dish in dishes:
        picks = default_choices(dish)
        if picks == [None]:
            raise PricingError(f"„{dish.name}“ kann nicht in einem Menü bestellt werden.")
        price = dish.price + sum((o.price for _, o in picks), ZERO)
        total += price
        components.append(
            {
                "course": dish.category.code,
                "dish": dish.pk,
                "name": dish.name,
                "choice": ", ".join(o.name for _, o in picks),  # Standardauswahl, z. B. „Klein“
                "price": f"{price:.2f}",
            }
        )
    return PricedLine(
        kind="menu",
        name=f"{len(dishes)}-Gänge-Menü",
        unit_price=total,
        quantity=line["quantity"],
        available=all(d.is_available for d in dishes),
        note=line.get("note", "").strip(),
        components=components,
    )


def price_cart(
    lines: list[dict],
    *,
    strict: bool = False,
    tip: Decimal = ZERO,
    scheduled_for: datetime | None = None,
) -> PricedCart:
    """Berechnet einen Warenkorb.

    `strict=False` (Vorschau): Nicht verfügbare Positionen, ein unterschrittener Mindestbestellwert, ein
    geschlossenes Restaurant oder eine ungültige Wunschzeit werden als Hinweis gemeldet.
    `strict=True` (Bestellung): Dieselben Fälle sind Fehler.
    """
    if not lines:
        return PricedCart(None, [], ZERO, ZERO, ZERO, ZERO, ZERO, ZERO, [])

    items = _load_items(lines)
    restaurants = {
        items[i].restaurant_id for line in lines for i in ([line["dish"]] if line["type"] == "dish" else line["dishes"])
    }
    if len(restaurants) > 1:
        raise PricingError("Ein Warenkorb darf nur Artikel eines Restaurants enthalten.")

    restaurant = next(iter(items.values())).restaurant
    if not restaurant.is_active:
        raise PricingError("Dieses Restaurant nimmt aktuell keine Bestellungen an.")

    priced = [_dish_line(l, items) if l["type"] == "dish" else _menu_line(l, items) for l in lines]

    issues: list[str] = []

    def problem(message: str) -> None:
        if strict:
            raise PricingError(message)
        issues.append(message)

    unavailable = [p.name for p in priced if not p.available]
    if unavailable:
        if strict:
            raise UnavailableError(unavailable)
        issues.append(f"Nicht mehr verfügbar: {', '.join(unavailable)}.")

    status = opening_status(restaurant)
    schedule_error = None
    if scheduled_for is not None:
        if (schedule_error := validate_schedule(restaurant, scheduled_for)) is not None:
            problem(schedule_error)
    elif status["is_open"] is False:
        hint = f" ({status['next_open']})" if status["next_open"] else ""
        problem(f"Das Restaurant hat gerade geschlossen{hint}. Wähle eine Wunschzeit innerhalb der Öffnungszeiten.")

    subtotal = sum((p.line_total for p in priced), ZERO)
    missing = max(ZERO, restaurant.min_order - subtotal)
    if missing > 0:
        problem(
            f"Der Mindestbestellwert von {restaurant.min_order:.2f} € ist nicht erreicht (es fehlen {missing:.2f} €)."
            if strict
            else f"Mindestbestellwert noch nicht erreicht (es fehlen {missing:.2f} €)."
        )

    return PricedCart(
        restaurant=restaurant,
        lines=priced,
        subtotal=subtotal,
        delivery_fee=restaurant.delivery_fee,
        tip=tip,
        total=subtotal + restaurant.delivery_fee + tip,
        min_order=restaurant.min_order,
        min_order_missing=missing,
        issues=issues,
        status=status,
        schedule_error=schedule_error,
    )
