import pytest

from catalog.models import MenuItem

pytestmark = pytest.mark.django_db


def test_cuisines_and_allergens_are_listed(api, seeded):
    cuisines = api.get("/api/v1/cuisines/").json()
    assert [c["id"] for c in cuisines][:3] == ["italian", "asian", "mexican"]
    assert len(cuisines) == 10
    assert {"gluten", "milk", "celery"} <= {a["id"] for a in api.get("/api/v1/allergens/").json()}


def test_menu_item_shape_matches_frontend_contract(api, seeded):
    items = api.get("/api/v1/menu-items/?restaurant=bella-italia").json()
    pizza = next(i for i in items if i["name"] == "Pizza Margherita")
    assert pizza["restaurant"] == "bella-italia"
    assert pizza["course"] == "main" and pizza["diet"] == "vegetarian"
    assert set(pizza["allergens"]) == {"gluten", "milk"}
    assert pizza["price"] == "10.90"
    assert pizza["allergen_info_complete"] is True
    extras = next(g for g in pizza["option_groups"] if g["name"] == "Extras")
    assert extras["required"] is False and extras["max_select"] == 2
    assert {o["id"] for o in extras["options"]} == {"extra-cheese", "buffalo"}


def test_required_option_group_is_exposed(api, seeded):
    items = api.get("/api/v1/menu-items/?restaurant=bella-italia").json()
    salami = next(i for i in items if i["name"] == "Pizza Salami")
    size = salami["option_groups"][0]
    assert size["name"] == "Größe" and size["required"] is True and (size["min_select"], size["max_select"]) == (1, 1)
    assert [(o["id"], o["price"], o["is_default"]) for o in size["options"]] == [
        ("klein-26-cm", "0.00", True),
        ("gross-32-cm", "3.00", False),
    ]


def test_menu_item_filters(api, seeded):
    vegan_mains = api.get("/api/v1/menu-items/?course=main&diet=vegan").json()
    assert vegan_mains and all(i["course"] == "main" and i["diet"] == "vegan" for i in vegan_mains)
    available = api.get("/api/v1/menu-items/?restaurant=bella-italia&available=true").json()
    assert "Saltimbocca alla Romana" not in {i["name"] for i in available}
    everything = api.get("/api/v1/menu-items/?restaurant=bella-italia").json()
    assert "Saltimbocca alla Romana" in {i["name"] for i in everything}
    assert all(i["popular"] for i in api.get("/api/v1/menu-items/?popular=1").json())


def test_unknown_allergen_info_is_never_reported_as_complete(api, seeded):
    MenuItem.objects.filter(restaurant__slug="bella-italia", slug="caprese").update(allergen_info_complete=False)
    caprese = next(i for i in api.get("/api/v1/menu-items/?restaurant=bella-italia").json() if i["name"] == "Caprese")
    assert caprese["allergen_info_complete"] is False


def test_menu_item_list_avoids_n_plus_one(api, seeded, django_assert_max_num_queries):
    with django_assert_max_num_queries(7):
        assert len(api.get("/api/v1/menu-items/").json()) == 125


def test_catalog_is_read_only(api, seeded):
    assert api.post("/api/v1/menu-items/", {"name": "x"}).status_code == 405
    assert api.patch("/api/v1/menu-items/1/", {"price": "0.01"}).status_code in (401, 403, 405)
