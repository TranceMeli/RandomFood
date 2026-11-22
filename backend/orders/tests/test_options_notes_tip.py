import pytest

from catalog.models import MenuItem, ProductOption
from orders.models import Order

pytestmark = pytest.mark.django_db

QUOTE = "/api/v1/cart/quote/"
ORDERS = "/api/v1/orders/"
DELIVERY = {"name": "A", "email": "a@example.com", "phone": "030123456", "street": "S 1", "zip_code": "10115", "city": "Berlin"}


def pk(restaurant: str, name: str) -> int:
    return MenuItem.objects.get(restaurant__slug=restaurant, name=name).pk


def salami(options=(), quantity=1, **extra):
    return {"type": "dish", "dish": pk("bella-italia", "Pizza Salami"), "options": list(options), "quantity": quantity, **extra}


def quote(api, lines, **extra):
    return api.post(QUOTE, {"lines": lines, **extra}, format="json")


def order(client, lines, **extra):
    return client.post(ORDERS, {"lines": lines, "delivery": DELIVERY, "payment_method": "card", **extra}, format="json")


def test_required_group_must_be_chosen(api, seeded):
    response = quote(api, [salami()])
    assert response.status_code == 400
    assert "Größe" in str(response.json())


def test_size_changes_the_price(api, seeded):
    small = quote(api, [salami(["klein-26-cm"])]).json()["lines"][0]
    large = quote(api, [salami(["gross-32-cm"])]).json()["lines"][0]
    assert (small["unit_price"], large["unit_price"]) == ("11.90", "14.90")
    assert large["options"] == [{"id": "gross-32-cm", "group": "Größe", "name": "Groß (32 cm)", "price": "3.00"}]


def test_size_and_extras_combine(api, seeded):
    line = quote(api, [salami(["gross-32-cm", "extra-cheese", "buffalo"], quantity=2)]).json()["lines"][0]
    assert line["unit_price"] == "18.90"  # 11,90 + 3,00 + 1,50 + 2,50
    assert line["line_total"] == "37.80"


def test_only_one_option_in_a_single_choice_group(api, seeded):
    response = quote(api, [salami(["klein-26-cm", "gross-32-cm"])])
    assert response.status_code == 400 and "höchstens 1" in str(response.json())


def test_options_of_other_dishes_are_rejected(api, seeded):
    lasagne = {"type": "dish", "dish": pk("bella-italia", "Lasagne"), "options": ["extra-cheese"]}
    assert quote(api, [lasagne]).status_code == 400


def test_options_chosen_twice_count_once(api, seeded):
    line = quote(api, [salami(["klein-26-cm", "extra-cheese", "extra-cheese"])]).json()["lines"][0]
    assert line["unit_price"] == "13.40"


def test_butter_chicken_requires_spice_level_but_costs_nothing_extra(api, seeded):
    chicken = {"type": "dish", "dish": pk("spice-house", "Butter Chicken"), "quantity": 1}
    assert quote(api, [chicken]).status_code == 400
    line = quote(api, [{**chicken, "options": ["scharf"]}]).json()["lines"][0]
    assert line["unit_price"] == "14.90" and line["options"][0]["group"] == "Schärfegrad"


def test_note_is_stored_trimmed_and_returned(auth, seeded):
    response = order(auth, [salami(["klein-26-cm"], quantity=2, note="  ohne Basilikum  ")])
    assert response.status_code == 201
    item = response.json()["items"][0]
    assert item["note"] == "ohne Basilikum"
    assert Order.objects.get().items.get().note == "ohne Basilikum"


def test_note_has_a_length_limit_and_never_affects_the_price(api, seeded):
    assert quote(api, [salami(["klein-26-cm"], note="x" * 141)]).status_code == 400
    plain = quote(api, [salami(["klein-26-cm"])]).json()["total"]
    noted = quote(api, [salami(["klein-26-cm"], note="extra knusprig, bitte")]).json()["total"]
    assert plain == noted


def menu_with_salami():
    return {
        "type": "menu",
        "dishes": [pk("bella-italia", "Caprese"), pk("bella-italia", "Pizza Salami"), pk("bella-italia", "Panna Cotta")],
    }


def test_menus_use_the_default_choice_of_required_groups(api, seeded):
    line = quote(api, [menu_with_salami()]).json()["lines"][0]
    pizza = next(c for c in line["components"] if c["name"] == "Pizza Salami")
    assert pizza["choice"] == "Klein (26 cm)" and pizza["price"] == "11.90"
    assert pizza["dish"] == pk("bella-italia", "Pizza Salami")
    assert line["unit_price"] == "26.90"  # 8,50 + 11,90 + 6,50


def test_dish_without_default_cannot_be_part_of_a_menu(api, seeded):
    ProductOption.objects.filter(code="klein-26-cm").update(is_default=False)
    response = quote(api, [menu_with_salami()])
    assert response.status_code == 400 and "Menü" in str(response.json())


def test_tip_is_added_to_the_total_but_not_to_the_subtotal(api, seeded):
    lines = [{"type": "dish", "dish": pk("bella-italia", "Lasagne"), "quantity": 2}]
    data = quote(api, lines, tip="2.00").json()
    assert (data["subtotal"], data["tip"], data["total"]) == ("27.80", "2.00", "32.29")


@pytest.mark.parametrize("tip", ["-1", "50.01", "abc"])
def test_invalid_tips_are_rejected(api, seeded, tip):
    lines = [{"type": "dish", "dish": pk("bella-italia", "Lasagne"), "quantity": 2}]
    assert quote(api, lines, tip=tip).status_code == 400


def test_tip_is_stored_with_the_order_and_charged(auth, seeded):
    lines = [{"type": "dish", "dish": pk("bella-italia", "Lasagne"), "quantity": 2}]
    created = order(auth, lines, tip="3.00").json()
    assert (created["tip"], created["total"]) == ("3.00", "33.29")
    assert created["payment"]["amount"] == "33.29"
