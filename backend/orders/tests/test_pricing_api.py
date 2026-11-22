import pytest

from catalog.models import MenuItem

pytestmark = pytest.mark.django_db

QUOTE = "/api/v1/cart/quote/"


def pk(restaurant: str, name: str) -> int:
    return MenuItem.objects.get(restaurant__slug=restaurant, name=name).pk


def dish(restaurant, name, quantity=1, options=()):
    return {"type": "dish", "dish": pk(restaurant, name), "quantity": quantity, "options": list(options)}


def test_empty_cart_quote(api, seeded):
    data = api.post(QUOTE, {"lines": []}, format="json").json()
    assert data["lines"] == [] and data["total"] == "0.00"


def test_prices_are_computed_by_the_server(api, seeded):
    lines = [dish("bella-italia", "Pizza Margherita", 2, ["extra-cheese"]), dish("bella-italia", "Tiramisù")]
    data = api.post(QUOTE, {"lines": lines}, format="json").json()
    pizza = data["lines"][0]
    assert pizza["unit_price"] == "12.40" and pizza["line_total"] == "24.80"  # 10,90 + 1,50 Extra Käse
    assert pizza["options"] == [{"id": "extra-cheese", "group": "Extras", "name": "Extra Käse", "price": "1.50"}]
    assert data["subtotal"] == "31.70"
    assert data["delivery_fee"] == "2.49" and data["total"] == "34.19"
    assert data["issues"] == []


def test_client_supplied_prices_are_ignored(api, seeded):
    line = {**dish("bella-italia", "Pizza Margherita"), "unit_price": "0.01", "price": 0, "line_total": "0.01"}
    data = api.post(QUOTE, {"lines": [line], "total": "0.01"}, format="json").json()
    assert data["lines"][0]["unit_price"] == "10.90"


def test_menu_line_is_priced_from_its_dishes(api, seeded):
    ids = [pk("bella-italia", "Caprese"), pk("bella-italia", "Lasagne"), pk("bella-italia", "Panna Cotta")]
    data = api.post(QUOTE, {"lines": [{"type": "menu", "dishes": ids, "quantity": 2}]}, format="json").json()
    menu = data["lines"][0]
    assert menu["name"] == "3-Gänge-Menü" and menu["unit_price"] == "28.90" and menu["line_total"] == "57.80"
    assert [c["course"] for c in menu["components"]] == ["starter", "main", "dessert"]


def test_menu_dishes_may_arrive_in_any_order(api, seeded):
    ids = [pk("bella-italia", "Panna Cotta"), pk("bella-italia", "Caprese"), pk("bella-italia", "Lasagne")]
    data = api.post(QUOTE, {"lines": [{"type": "menu", "dishes": ids}]}, format="json").json()
    assert [c["course"] for c in data["lines"][0]["components"]] == ["starter", "main", "dessert"]


@pytest.mark.parametrize(
    "lines",
    [
        # zwei Hauptgänge sind keine gültige Gangfolge
        [{"type": "menu", "dishes": ["bella-italia:Lasagne", "bella-italia:Pasta Carbonara"]}],
        # Gericht ohne ID
        [{"type": "dish"}],
        # Menge außerhalb des erlaubten Bereichs
        [{"type": "dish", "dish": "bella-italia:Lasagne", "quantity": 0}],
        [{"type": "dish", "dish": "bella-italia:Lasagne", "quantity": 21}],
        # unbekannte Option
        [{"type": "dish", "dish": "bella-italia:Lasagne", "options": ["gratis-ferrari"]}],
        # unbekannte Gerichts-ID
        [{"type": "dish", "dish": 999999}],
    ],
)
def test_invalid_carts_are_rejected(api, seeded, lines):
    def resolve(value):
        if isinstance(value, str) and ":" in value:
            return pk(*value.split(":"))
        return value

    resolved = [
        {k: ([resolve(v) for v in val] if isinstance(val, list) else resolve(val)) for k, val in line.items()} for line in lines
    ]
    assert api.post(QUOTE, {"lines": resolved}, format="json").status_code == 400


def test_mixed_restaurants_are_rejected(api, seeded):
    lines = [dish("bella-italia", "Lasagne"), dish("wok-and-roll", "Pad Thai")]
    response = api.post(QUOTE, {"lines": lines}, format="json")
    assert response.status_code == 400 and "eines Restaurants" in str(response.json())


def test_unavailable_and_min_order_are_reported_not_fatal(api, seeded):
    lines = [dish("bella-italia", "Saltimbocca alla Romana")]  # nicht verfügbar, 17,90 €
    data = api.post(QUOTE, {"lines": lines}, format="json").json()
    assert data["lines"][0]["available"] is False
    assert any("Nicht mehr verfügbar" in i for i in data["issues"])
    small = api.post(QUOTE, {"lines": [dish("bella-italia", "Gelato (3 Kugeln)")]}, format="json").json()
    assert small["min_order_missing"] == "9.10" and any("Mindestbestellwert" in i for i in small["issues"])


def test_free_delivery_restaurant(api, seeded):
    data = api.post(QUOTE, {"lines": [dish("burger-barn", "Classic Cheeseburger")]}, format="json").json()
    assert data["delivery_fee"] == "0.00" and data["total"] == data["subtotal"]
