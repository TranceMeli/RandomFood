import pytest

from accounts.models import User
from menu_generator.models import GeneratedMenu, SavedMenu

pytestmark = pytest.mark.django_db

GENERATE = "/api/v1/menu-generator/generate/"
SWAP = "/api/v1/menu-generator/swap/"
VALIDATE = "/api/v1/menu-generator/validate/"
SAVED = "/api/v1/saved-menus/"


def body(**settings):
    return {"settings": {"cuisine": "italian", "diet": "all", "course_count": 3, "max_budget": "40", **settings}}


def to_state(menu: dict) -> dict:
    """Menü aus der Antwort in das Eingabeformat zurückübersetzen."""
    return {
        "restaurant": menu["restaurant"],
        "slots": [{"course": s["course"], "dish": s["dish"]["id"], "locked": s["locked"]} for s in menu["slots"]],
    }


def test_generate_is_public_and_returns_full_dishes(api, seeded):
    response = api.post(GENERATE, body(), format="json")
    assert response.status_code == 200
    menu = response.json()
    assert menu["restaurant"] == "bella-italia"
    assert [s["course"] for s in menu["slots"]] == ["starter", "main", "dessert"]
    assert float(menu["total"]) <= 40 and menu["issues"] == []
    assert {"name", "price", "allergens", "allergen_info_complete"} <= menu["slots"][0]["dish"].keys()


def test_generate_failure_is_422_with_suggestions(api, seeded):
    response = api.post(GENERATE, body(max_budget="10"), format="json")
    assert response.status_code == 422
    data = response.json()
    assert data["reason"] == "budget" and data["message"] and data["suggestions"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"diet": "carnivore"},
        {"course_count": 7},
        {"max_budget": "-5"},
        {"max_budget": "100000"},
        {"cuisine": "atlantis"},
        {"excluded_allergens": ["unobtainium"]},
        {"excluded_dishes": ["abc"]},
    ],
)
def test_generate_rejects_invalid_settings(api, seeded, overrides):
    assert api.post(GENERATE, body(**overrides), format="json").status_code == 400


def test_generate_without_settings_is_400(api, seeded):
    assert api.post(GENERATE, {}, format="json").status_code == 400


def test_locked_course_is_kept_on_regeneration(api, seeded):
    first = api.post(GENERATE, body(max_budget="60"), format="json").json()
    state = to_state(first)
    for slot in state["slots"]:
        slot["locked"] = slot["course"] == "main"
    main_id = next(s["dish"] for s in state["slots"] if s["course"] == "main")
    for _ in range(5):
        data = api.post(GENERATE, {**body(max_budget="60"), "menu": state}, format="json").json()
        assert data["restaurant"] == first["restaurant"]
        assert next(s for s in data["slots"] if s["course"] == "main")["dish"]["id"] == main_id


def test_swap_replaces_only_requested_course(api, seeded):
    menu = api.post(GENERATE, body(max_budget="60"), format="json").json()
    response = api.post(SWAP, {**body(max_budget="60"), "menu": to_state(menu), "course": "dessert"}, format="json")
    assert response.status_code == 200
    new = response.json()
    old_ids = {s["course"]: s["dish"]["id"] for s in menu["slots"]}
    new_ids = {s["course"]: s["dish"]["id"] for s in new["slots"]}
    assert new_ids["dessert"] != old_ids["dessert"]
    assert {c: i for c, i in new_ids.items() if c != "dessert"} == {c: i for c, i in old_ids.items() if c != "dessert"}


def test_swap_rejects_course_not_in_menu(api, seeded):
    menu = api.post(GENERATE, body(), format="json").json()
    response = api.post(SWAP, {**body(), "menu": to_state(menu), "course": "soup"}, format="json")
    assert response.status_code == 400


def test_client_cannot_smuggle_foreign_or_mismatched_dishes(api, seeded):
    menu = api.post(GENERATE, body(), format="json").json()
    state = to_state(menu)
    other = api.post(GENERATE, body(cuisine="asian"), format="json").json()
    foreign = {**state, "slots": [{**state["slots"][0], "dish": other["slots"][0]["dish"]["id"]}, *state["slots"][1:]]}
    assert api.post(VALIDATE, {**body(), "menu": foreign}, format="json").status_code == 400
    wrong_course = {**state, "slots": [{**state["slots"][0], "course": "main"}, *state["slots"][1:]]}
    assert api.post(VALIDATE, {**body(), "menu": wrong_course}, format="json").status_code == 400
    assert api.post(VALIDATE, {**body(), "menu": {"restaurant": "x", "slots": []}}, format="json").status_code == 400


def test_validate_reports_issues_after_setting_changes(api, seeded):
    menu = api.post(GENERATE, body(max_budget="60"), format="json").json()
    ok = api.post(VALIDATE, {**body(max_budget="60"), "menu": to_state(menu)}, format="json")
    assert ok.json() == {"issues": []}
    tight = api.post(VALIDATE, {**body(max_budget="5"), "menu": to_state(menu)}, format="json")
    assert tight.json()["issues"]


def test_suggestions(api, seeded):
    data = api.get("/api/v1/menu-generator/suggestions/?count=3").json()
    assert len(data) == 3 and len({s["cuisine"] for s in data}) == 3
    assert all(len(s["menu"]["slots"]) == 3 for s in data)


def test_generator_endpoints_are_throttled(api, seeded, settings):
    from rest_framework.throttling import ScopedRateThrottle

    original = ScopedRateThrottle.THROTTLE_RATES
    ScopedRateThrottle.THROTTLE_RATES = {**original, "generator": "3/min"}
    try:
        from django.core.cache import cache

        cache.clear()
        codes = [api.get("/api/v1/menu-generator/suggestions/").status_code for _ in range(5)]
    finally:
        ScopedRateThrottle.THROTTLE_RATES = original
        cache.clear()
    assert codes[:3] == [200, 200, 200] and codes[-1] == 429


def test_saving_requires_authentication(api, seeded):
    assert api.get(SAVED).status_code == 401
    assert api.post(SAVED, {}, format="json").status_code == 401


def test_save_list_and_delete_own_menu(auth, seeded, customer):
    menu = auth.post(GENERATE, body(), format="json").json()
    response = auth.post(SAVED, {"name": "Freitagabend", "menu": to_state(menu)}, format="json")
    assert response.status_code == 201
    saved = response.json()
    assert saved["name"] == "Freitagabend" and saved["restaurant"] == "bella-italia"
    assert saved["total"] == menu["total"] and len(saved["items"]) == 3
    assert [m["id"] for m in auth.get(SAVED).json()] == [saved["id"]]
    assert auth.delete(f"{SAVED}{saved['id']}/").status_code == 204
    assert auth.get(SAVED).json() == []
    assert not GeneratedMenu.objects.exists()


def test_saved_prices_come_from_the_database_not_the_client(auth, seeded):
    menu = auth.post(GENERATE, body(), format="json").json()
    payload = {"menu": to_state(menu), "total": "0.01"}
    payload["menu"]["slots"][0]["price"] = "0.01"
    saved = auth.post(SAVED, payload, format="json").json()
    assert saved["total"] == menu["total"]


def test_saved_menus_are_private(auth, seeded, other_customer):
    menu = auth.post(GENERATE, body(), format="json").json()
    mine = auth.post(SAVED, {"menu": to_state(menu)}, format="json").json()
    foreign = GeneratedMenu.objects.create(restaurant=GeneratedMenu.objects.get(pk=SavedMenu.objects.get().menu_id).restaurant, total_price=1)
    their = SavedMenu.objects.create(user=other_customer, menu=foreign, name="geheim")
    assert [m["id"] for m in auth.get(SAVED).json()] == [mine["id"]]
    assert auth.delete(f"{SAVED}{their.pk}/").status_code == 404
    assert SavedMenu.objects.filter(pk=their.pk).exists()


def test_cannot_save_unavailable_dish(auth, seeded):
    from catalog.models import MenuItem

    menu = auth.post(GENERATE, body(), format="json").json()
    MenuItem.objects.filter(pk=menu["slots"][1]["dish"]["id"]).update(is_available=False)
    response = auth.post(SAVED, {"menu": to_state(menu)}, format="json")
    assert response.status_code == 400 and not SavedMenu.objects.exists()


def test_save_limit(auth, seeded, customer, monkeypatch):
    import menu_generator.views as views

    monkeypatch.setattr(views, "MAX_SAVED_MENUS", 1)
    menu = auth.post(GENERATE, body(), format="json").json()
    assert auth.post(SAVED, {"menu": to_state(menu)}, format="json").status_code == 201
    assert auth.post(SAVED, {"menu": to_state(menu)}, format="json").status_code == 400
    assert User.objects.get(pk=customer.pk).saved_menus.count() == 1
