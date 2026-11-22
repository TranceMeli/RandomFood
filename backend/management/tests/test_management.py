from decimal import Decimal

import pytest

from accounts.models import User, UserRole
from catalog.models import MenuItem
from orders.models import Order
from restaurants.models import Restaurant

pytestmark = pytest.mark.django_db

M = "/api/v1/manage"
PW = "s3cret-Pass-123"

DELIVERY = {"name": "A", "email": "a@example.com", "phone": "030123456", "street": "S 1", "zip_code": "10115", "city": "Berlin"}


@pytest.fixture
def wok_owner(db, seeded):
    user = User.objects.create_user("wok-owner", "wok@example.com", PW, role=UserRole.RESTAURANT)
    Restaurant.objects.filter(slug="wok-and-roll").update(owner=user)
    return user


@pytest.fixture
def admin(db):
    return User.objects.create_user("chef", "chef@example.com", PW, role=UserRole.ADMIN)


def item_payload(restaurant="bella-italia", **overrides):
    return {
        "restaurant": restaurant,
        "name": "Calzone",
        "description": "Gefüllte Pizza",
        "price": "11.50",
        "course": "main",
        "diet": "vegetarian",
        "allergens": ["gluten", "milk"],
        "allergen_info_complete": True,
        "is_available": True,
        "option_groups": [
            {"name": "Extras", "min_select": 0, "max_select": 2, "options": [{"name": "Extra Käse", "price": "1.50"}]}
        ],
        **overrides,
    }


def place_order(client, restaurant="bella-italia", dish="Lasagne", quantity=2):
    pk = MenuItem.objects.get(restaurant__slug=restaurant, name=dish).pk
    body = {"lines": [{"type": "dish", "dish": pk, "quantity": quantity}], "delivery": DELIVERY, "payment_method": "card"}
    response = client.post("/api/v1/orders/", body, format="json")
    assert response.status_code == 201, response.content
    return response.json()


@pytest.mark.parametrize(
    "path", ["restaurants/", "menu-items/", "stats/", "users/", "cuisines/", "categories/"]
)
def test_anonymous_is_rejected_everywhere(api, seeded, path):
    assert api.get(f"{M}/{path}").status_code == 401


@pytest.mark.parametrize(
    "path", ["restaurants/", "menu-items/", "stats/", "users/", "cuisines/", "categories/"]
)
def test_customers_have_no_management_access(auth, seeded, path):
    assert auth.get(f"{M}/{path}").status_code == 403


@pytest.mark.parametrize("path", ["users/", "cuisines/", "categories/"])
def test_restaurant_owners_have_no_admin_access(seeded, owner, client_for, path):
    assert client_for(owner).get(f"{M}/{path}").status_code == 403


def test_role_cannot_be_escalated_by_the_customer(auth, seeded, customer):
    assert auth.patch("/api/v1/auth/me/", {"role": "admin"}, format="json").status_code == 200
    customer.refresh_from_db()
    assert customer.role == UserRole.CUSTOMER
    assert auth.get(f"{M}/users/").status_code == 403


def test_owner_sees_only_their_restaurants(seeded, owner, client_for):
    client = client_for(owner)
    assert [r["id"] for r in client.get(f"{M}/restaurants/").json()] == ["bella-italia"]
    assert client.get(f"{M}/restaurants/wok-and-roll/").status_code == 404
    assert client.patch(f"{M}/restaurants/wok-and-roll/", {"description": "gehackt"}, format="json").status_code == 404
    assert Restaurant.objects.get(slug="wok-and-roll").description != "gehackt"


def test_owner_updates_operating_data_but_not_ownership(seeded, owner, wok_owner, client_for):
    client = client_for(owner)
    response = client.patch(
        f"{M}/restaurants/bella-italia/",
        {"description": "Neu", "delivery_fee": "3.50", "min_order": "20.00", "eta_min": 30, "eta_max": 50, "is_active": True,
         "owner": wok_owner.pk, "cuisines": ["asian"], "name": "Bella Nuova"},
        format="json",
    )
    assert response.status_code == 200, response.content
    r = Restaurant.objects.get(slug="bella-italia")
    assert (r.description, r.delivery_fee, r.min_order, r.eta_max) == ("Neu", Decimal("3.50"), Decimal("20.00"), 50)
    assert r.name == "Bella Nuova" and r.slug == "bella-italia"  # Slug bleibt stabil
    assert r.owner_id == owner.pk  # Eigentümer nicht änderbar
    assert [c.slug for c in r.cuisines.all()] == ["italian"]  # Küchen nicht änderbar


@pytest.mark.parametrize(
    "patch", [{"eta_min": 50, "eta_max": 20}, {"delivery_fee": "-1"}, {"min_order": "-5"}, {"eta_min": -1}]
)
def test_restaurant_data_is_validated(seeded, owner, client_for, patch):
    assert client_for(owner).patch(f"{M}/restaurants/bella-italia/", patch, format="json").status_code == 400


def test_new_fees_apply_to_server_pricing(seeded, owner, client_for, api):
    client_for(owner).patch(f"{M}/restaurants/bella-italia/", {"delivery_fee": "4.00"}, format="json")
    pk = MenuItem.objects.get(restaurant__slug="bella-italia", name="Lasagne").pk
    quote = api.post("/api/v1/cart/quote/", {"lines": [{"type": "dish", "dish": pk, "quantity": 2}]}, format="json").json()
    assert quote["delivery_fee"] == "4.00" and quote["total"] == "31.80"


def test_owner_can_pause_the_restaurant(seeded, owner, client_for, api):
    client_for(owner).patch(f"{M}/restaurants/bella-italia/", {"is_active": False}, format="json")
    assert "bella-italia" not in [r["id"] for r in api.get("/api/v1/restaurants/").json()]
    pk = MenuItem.objects.get(restaurant__slug="bella-italia", name="Lasagne").pk
    assert api.post("/api/v1/cart/quote/", {"lines": [{"type": "dish", "dish": pk, "quantity": 2}]}, format="json").status_code == 400


def test_opening_hours_update_and_validation(seeded, owner, client_for, api):
    client = client_for(owner)
    week = [{"weekday": d, "opens": "10:00", "closes": "20:00"} for d in range(5)] + [
        {"weekday": 5, "opens": None, "closes": None},
        {"weekday": 6, "opens": None, "closes": None},
    ]
    response = client.put(f"{M}/restaurants/bella-italia/hours/", week, format="json")
    assert response.status_code == 200
    assert response.json()["hours"][5] == {"weekday": 5, "opens": None, "closes": None}
    public = api.get("/api/v1/restaurants/bella-italia/").json()["hours"]
    assert public == [{"days": "Mo – Fr", "time": "10:00 – 20:00"}, {"days": "Sa – So", "time": "Ruhetag"}]

    bad = [{"weekday": 0, "opens": "20:00", "closes": "10:00"}]
    assert client.put(f"{M}/restaurants/bella-italia/hours/", bad, format="json").status_code == 400
    dup = [{"weekday": 1, "opens": "10:00", "closes": "11:00"}, {"weekday": 1, "opens": "10:00", "closes": "12:00"}]
    assert client.put(f"{M}/restaurants/bella-italia/hours/", dup, format="json").status_code == 400
    half = [{"weekday": 2, "opens": "10:00", "closes": None}]
    assert client.put(f"{M}/restaurants/bella-italia/hours/", half, format="json").status_code == 400
    assert client_for(owner).put(f"{M}/restaurants/wok-and-roll/hours/", week, format="json").status_code == 404


def test_owner_cannot_create_or_delete_restaurants(seeded, owner, client_for):
    client = client_for(owner)
    assert client.post(f"{M}/restaurants/", {"name": "Schwarzmarkt"}, format="json").status_code == 403
    assert client.delete(f"{M}/restaurants/bella-italia/").status_code == 403


def test_owner_creates_a_dish_which_becomes_public(seeded, owner, client_for, api):
    response = client_for(owner).post(f"{M}/menu-items/", item_payload(), format="json")
    assert response.status_code == 201, response.content
    data = response.json()
    assert data["price"] == "11.50" and data["option_groups"][0]["options"][0]["id"] == "extra-kaese"
    public = [i for i in api.get("/api/v1/menu-items/?restaurant=bella-italia").json() if i["name"] == "Calzone"]
    assert len(public) == 1 and set(public[0]["allergens"]) == {"gluten", "milk"}


def test_dish_slugs_are_unique_per_restaurant(seeded, owner, client_for):
    client = client_for(owner)
    assert client.post(f"{M}/menu-items/", item_payload(), format="json").status_code == 201
    assert client.post(f"{M}/menu-items/", item_payload(), format="json").status_code == 201
    slugs = list(MenuItem.objects.filter(restaurant__slug="bella-italia", name="Calzone").values_list("slug", flat=True))
    assert sorted(slugs) == ["calzone", "calzone-2"]


def test_owner_cannot_create_dishes_for_foreign_restaurants(seeded, owner, client_for):
    response = client_for(owner).post(f"{M}/menu-items/", item_payload(restaurant="wok-and-roll"), format="json")
    assert response.status_code == 400
    assert not MenuItem.objects.filter(name="Calzone").exists()


@pytest.mark.parametrize(
    "override",
    [
        {"price": "0"},
        {"price": "-3"},
        {"price": "100000"},
        {"price": "abc"},
        {"name": ""},
        {"course": "brunch"},
        {"diet": "carnivore"},
        {"allergens": ["unobtainium"]},
        {"option_groups": [{"name": "G", "options": [{"name": "A", "price": "1"}, {"name": "a", "price": "2"}]}]},
        {"option_groups": [{"name": "G", "options": [{"name": "A", "price": "-1"}]}]},
        {"option_groups": [{"name": "G", "options": []}]},
        {"option_groups": [{"name": "G", "min_select": 2, "max_select": 1, "options": [{"name": "A", "price": "0"}]}]},
        # Pflichtgruppe ohne Standardoption, mit kostenpflichtiger Standardoption oder mit zu wenig Optionen
        {"option_groups": [{"name": "Größe", "min_select": 1, "options": [{"name": "S", "price": "0"}, {"name": "L", "price": "2"}]}]},
        {"option_groups": [{"name": "Größe", "min_select": 1, "options": [{"name": "S", "price": "1", "is_default": True}]}]},
        {"option_groups": [{"name": "A", "options": [{"name": "x", "price": "0"}]}, {"name": "a", "options": [{"name": "y", "price": "0"}]}]},
    ],
)
def test_dish_input_is_validated(seeded, owner, client_for, override):
    assert client_for(owner).post(f"{M}/menu-items/", item_payload(**override), format="json").status_code == 400


def test_owner_edits_price_and_availability_and_pricing_follows(seeded, owner, client_for, api):
    client = client_for(owner)
    pk = MenuItem.objects.get(restaurant__slug="bella-italia", name="Lasagne").pk
    assert client.patch(f"{M}/menu-items/{pk}/", {"price": "15.00"}, format="json").status_code == 200
    quote = api.post("/api/v1/cart/quote/", {"lines": [{"type": "dish", "dish": pk, "quantity": 1}]}, format="json").json()
    assert quote["lines"][0]["unit_price"] == "15.00"
    client.patch(f"{M}/menu-items/{pk}/", {"is_available": False}, format="json")
    quote = api.post("/api/v1/cart/quote/", {"lines": [{"type": "dish", "dish": pk, "quantity": 1}]}, format="json").json()
    assert quote["lines"][0]["available"] is False


def test_unavailable_dishes_are_not_used_by_the_generator(seeded, owner, client_for, api):
    client = client_for(owner)
    for item in MenuItem.objects.filter(restaurant__slug="bella-italia", category__code="dessert"):
        client.patch(f"{M}/menu-items/{item.pk}/", {"is_available": False}, format="json")
    body = {"settings": {"cuisine": "italian", "diet": "all", "course_count": 3, "max_budget": "60"}}
    assert api.post("/api/v1/menu-generator/generate/", body, format="json").status_code == 422


def test_option_groups_are_replaced_on_update_and_kept_when_omitted(seeded, owner, client_for):
    client = client_for(owner)
    pk = client.post(f"{M}/menu-items/", item_payload(), format="json").json()["id"]
    kept = client.patch(f"{M}/menu-items/{pk}/", {"price": "12.00"}, format="json").json()
    assert [o["name"] for g in kept["option_groups"] for o in g["options"]] == ["Extra Käse"]
    size = {"name": "Größe", "min_select": 1, "max_select": 1, "options": [
        {"name": "Klein", "price": "0.00", "is_default": True}, {"name": "Groß", "price": "3.00"}]}
    replaced = client.patch(f"{M}/menu-items/{pk}/", {"option_groups": [size]}, format="json").json()
    group = replaced["option_groups"][0]
    assert [g["name"] for g in replaced["option_groups"]] == ["Größe"] and (group["min_select"], group["max_select"]) == (1, 1)
    assert [(o["id"], o["is_default"]) for o in group["options"]] == [("klein", True), ("gross", False)]
    assert client.patch(f"{M}/menu-items/{pk}/", {"option_groups": []}, format="json").json()["option_groups"] == []


def test_optional_groups_ignore_default_flags(seeded, owner, client_for):
    group = {"name": "Extras", "options": [{"name": "Käse", "price": "1", "is_default": True}]}
    data = client_for(owner).post(f"{M}/menu-items/", item_payload(option_groups=[group]), format="json").json()
    assert data["option_groups"][0]["options"][0]["is_default"] is False


def test_owner_can_edit_the_phone_number(seeded, owner, client_for):
    response = client_for(owner).patch(f"{M}/restaurants/bella-italia/", {"phone": "030 123 456"}, format="json")
    assert response.status_code == 200 and Restaurant.objects.get(slug="bella-italia").phone == "030 123 456"


def test_dish_cannot_be_moved_to_another_restaurant(seeded, owner, client_for):
    pk = MenuItem.objects.get(restaurant__slug="bella-italia", name="Lasagne").pk
    assert client_for(owner).patch(f"{M}/menu-items/{pk}/", {"restaurant": "wok-and-roll"}, format="json").status_code == 400


def test_foreign_dishes_are_invisible_and_untouchable(seeded, owner, client_for):
    client = client_for(owner)
    foreign = MenuItem.objects.get(restaurant__slug="wok-and-roll", name="Pad Thai")
    assert foreign.pk not in [i["id"] for i in client.get(f"{M}/menu-items/").json()]
    assert client.get(f"{M}/menu-items/{foreign.pk}/").status_code == 404
    assert client.patch(f"{M}/menu-items/{foreign.pk}/", {"price": "0.01"}, format="json").status_code == 404
    assert client.delete(f"{M}/menu-items/{foreign.pk}/").status_code == 404
    foreign.refresh_from_db()
    assert foreign.price == Decimal("13.50")


def test_owner_deletes_a_dish_but_old_orders_keep_their_snapshot(seeded, owner, auth, client_for):
    order = place_order(auth)
    pk = MenuItem.objects.get(restaurant__slug="bella-italia", name="Lasagne").pk
    assert client_for(owner).delete(f"{M}/menu-items/{pk}/").status_code == 204
    detail = auth.get(f"/api/v1/orders/{order['id']}/").json()
    assert detail["items"][0]["name"] == "Lasagne" and detail["total"] == order["total"]


def test_admin_manages_dishes_of_any_restaurant(seeded, admin, client_for):
    client = client_for(admin)
    assert client.post(f"{M}/menu-items/", item_payload(restaurant="wok-and-roll"), format="json").status_code == 201
    assert {i["restaurant"] for i in client.get(f"{M}/menu-items/").json()} >= {"bella-italia", "wok-and-roll"}
    assert all(i["restaurant"] == "wok-and-roll" for i in client.get(f"{M}/menu-items/?restaurant=wok-and-roll").json())


def test_admin_creates_restaurant_with_owner_and_cuisines(seeded, admin, client_for, wok_owner):
    client = client_for(admin)
    body = {"name": "Bella Italia", "description": "Zweitfiliale", "cuisines": ["italian"], "owner": wok_owner.pk,
            "delivery_fee": "1.00", "min_order": "10.00", "eta_min": 20, "eta_max": 30}
    response = client.post(f"{M}/restaurants/", body, format="json")
    assert response.status_code == 201, response.content
    assert response.json()["id"] == "bella-italia-2"  # Slug kollidiert nicht mit dem Original
    assert response.json()["cuisines"] == ["italian"] and response.json()["owner_name"] == "wok-owner"


def test_owner_field_only_accepts_restaurant_role_users(seeded, admin, client_for, customer):
    response = client_for(admin).patch(f"{M}/restaurants/bella-italia/", {"owner": customer.pk}, format="json")
    assert response.status_code == 400


def test_admin_can_change_cuisines_and_owner(seeded, admin, owner, wok_owner, client_for):
    client = client_for(admin)
    response = client.patch(f"{M}/restaurants/bella-italia/", {"cuisines": ["italian", "mediterranean"], "owner": wok_owner.pk}, format="json")
    assert response.status_code == 200
    assert set(response.json()["cuisines"]) == {"italian", "mediterranean"}
    assert client_for(owner).get(f"{M}/restaurants/bella-italia/").status_code == 404  # alter Besitzer verliert den Zugriff


def test_restaurant_with_orders_cannot_be_deleted(seeded, admin, auth, client_for):
    place_order(auth)
    client = client_for(admin)
    assert client.delete(f"{M}/restaurants/bella-italia/").status_code == 409
    created = client.post(f"{M}/restaurants/", {"name": "Wegwerf"}, format="json").json()["id"]
    assert client.delete(f"{M}/restaurants/{created}/").status_code == 204


def test_admin_lists_filters_and_changes_users(seeded, admin, customer, client_for):
    client = client_for(admin)
    assert {u["username"] for u in client.get(f"{M}/users/").json()} >= {"chef", "anna"}
    assert [u["username"] for u in client.get(f"{M}/users/?q=ann").json()] == ["anna"]
    assert all(u["role"] == "customer" for u in client.get(f"{M}/users/?role=customer").json())
    response = client.patch(f"{M}/users/{customer.pk}/", {"role": "restaurant", "is_active": False, "email": "x@y.de"}, format="json")
    assert response.status_code == 200
    customer.refresh_from_db()
    assert customer.role == UserRole.RESTAURANT and customer.is_active is False
    assert customer.email == "anna@example.com"  # E-Mail ist nicht über die Verwaltung änderbar


def test_deactivated_users_cannot_log_in(seeded, admin, customer, client_for, api):
    client_for(admin).patch(f"{M}/users/{customer.pk}/", {"is_active": False}, format="json")
    assert api.post("/api/v1/auth/token/", {"username": "anna", "password": PW}).status_code == 401


def test_admin_cannot_modify_own_account(seeded, admin, client_for):
    response = client_for(admin).patch(f"{M}/users/{admin.pk}/", {"role": "customer"}, format="json")
    assert response.status_code == 400
    admin.refresh_from_db()
    assert admin.role == UserRole.ADMIN


def test_user_deletion_is_not_offered(seeded, admin, customer, client_for):
    assert client_for(admin).delete(f"{M}/users/{customer.pk}/").status_code == 405


def test_cuisine_crud_and_delete_protection(seeded, admin, client_for):
    client = client_for(admin)
    created = client.post(f"{M}/cuisines/", {"name": "Peruanisch", "emoji": "🥔", "hue": 30, "sort_order": 99}, format="json")
    assert created.status_code == 201 and created.json()["id"] == "peruanisch"
    assert client.patch(f"{M}/cuisines/peruanisch/", {"name": "Peru"}, format="json").json()["id"] == "peruanisch"
    assert client.post(f"{M}/cuisines/", {"name": "X", "hue": 400}, format="json").status_code == 400
    assert client.delete(f"{M}/cuisines/italian/").status_code == 409  # Bella Italia hängt dran
    assert client.delete(f"{M}/cuisines/peruanisch/").status_code == 204


def test_categories_can_be_renamed_but_not_created(seeded, admin, client_for):
    client = client_for(admin)
    assert client.patch(f"{M}/categories/dessert/", {"name": "Nachtisch"}, format="json").status_code == 200
    assert client.post(f"{M}/categories/", {"name": "Brunch"}, format="json").status_code == 405
    assert client.delete(f"{M}/categories/main/").status_code == 405


def test_stats_are_scoped_to_the_owners_restaurants(seeded, owner, wok_owner, customer, client_for):
    c = client_for(customer)
    place_order(c)  # Bella: 2 × Lasagne = 27,80 + 2,49
    place_order(c, restaurant="wok-and-roll", dish="Pad Thai", quantity=2)
    cancelled = place_order(c)
    c.post(f"/api/v1/orders/{cancelled['id']}/status/", {"status": "cancelled"}, format="json")

    bella = client_for(owner).get(f"{M}/stats/").json()
    assert bella["orders_total"] == 2 and bella["orders_open"] == 1 and bella["orders_today"] == 2
    assert bella["revenue_total"] == "30.29"  # storniert zählt nicht
    assert bella["orders_by_status"]["cancelled"] == 1 and bella["restaurants"] == 1
    assert "users_total" not in bella

    wok = client_for(wok_owner).get(f"{M}/stats/").json()
    assert wok["orders_total"] == 1


def test_admin_stats_include_everything(seeded, admin, customer, client_for):
    place_order(client_for(customer))
    data = client_for(admin).get(f"{M}/stats/").json()
    assert data["restaurants"] == 7 and data["orders_total"] == 1 and data["users_total"] >= 2
    assert client_for(admin).get(f"{M}/stats/?restaurant=wok-and-roll").json()["orders_total"] == 0


def test_order_list_filters(seeded, owner, customer, client_for):
    c = client_for(customer)
    first = place_order(c)
    place_order(c, restaurant="wok-and-roll", dish="Pad Thai", quantity=2)
    boss = client_for(owner)
    boss.post(f"/api/v1/orders/{first['id']}/status/", {"status": "confirmed"}, format="json")

    assert [o["id"] for o in boss.get("/api/v1/orders/?scope=restaurant").json()] == [first["id"]]
    assert [o["id"] for o in boss.get("/api/v1/orders/?scope=restaurant&status=confirmed").json()] == [first["id"]]
    assert boss.get("/api/v1/orders/?scope=restaurant&status=pending").json() == []
    assert boss.get("/api/v1/orders/?scope=mine").json() == []  # Der Besitzer hat selbst nichts bestellt
    assert len(c.get("/api/v1/orders/?scope=mine").json()) == 2
    assert len(c.get("/api/v1/orders/?restaurant=wok-and-roll").json()) == 1
    # Filter erweitern nie die erlaubte Menge:
    assert boss.get("/api/v1/orders/?restaurant=wok-and-roll").json() == []
    assert Order.objects.count() == 2
