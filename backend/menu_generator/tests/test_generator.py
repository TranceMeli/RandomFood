import dataclasses
import random
from decimal import Decimal

import pytest

from menu_generator.services.catalog import load_catalog
from menu_generator.services.generator import (
    Failure,
    GeneratorSettings,
    Menu,
    course_structure,
    generate_menu,
    suggest_menus,
    swap_course,
    validate_menu,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def catalog(seeded):
    return load_catalog()


def settings(**overrides) -> GeneratorSettings:
    base = dict(cuisine=None, diet="all", course_count=3, max_budget=Decimal("35"))
    return GeneratorSettings(**{**base, **overrides})


def rng(seed: int) -> random.Random:
    return random.Random(seed)


def expect_menu(result) -> Menu:
    assert isinstance(result, Menu), getattr(result, "message", result)
    return result


def test_course_structures():
    assert course_structure(2) == ["main", "dessert"]
    assert course_structure(3) == ["starter", "main", "dessert"]
    assert course_structure(4) == ["starter", "soup", "main", "dessert"]


def test_complete_menu_from_exactly_one_restaurant_of_the_cuisine(catalog):
    for seed in range(20):
        menu = expect_menu(generate_menu(settings(cuisine="italian", course_count=4, max_budget=Decimal(60)), catalog, rng=rng(seed)))
        assert menu.restaurant == "bella-italia"
        assert [s.course for s in menu.slots] == ["starter", "soup", "main", "dessert"]
        assert {s.dish.restaurant for s in menu.slots} == {"bella-italia"}


def test_budget_and_availability_are_respected(catalog):
    for seed in range(30):
        menu = expect_menu(generate_menu(settings(max_budget=Decimal(25)), catalog, rng=rng(seed)))
        assert menu.total <= 25
        assert all(s.dish.available for s in menu.slots)


def test_money_is_exact_decimal(catalog):
    menu = expect_menu(generate_menu(settings(cuisine="italian", max_budget=Decimal(60)), catalog, rng=rng(1)))
    assert isinstance(menu.total, Decimal) and menu.total == menu.total.quantize(Decimal("0.01"))


def test_diets(catalog):
    for seed in range(20):
        vegan = expect_menu(generate_menu(settings(diet="vegan", max_budget=Decimal(60)), catalog, rng=rng(seed)))
        assert all(s.dish.diet_rank == 2 for s in vegan.slots)
        veg = expect_menu(generate_menu(settings(diet="vegetarian", max_budget=Decimal(60)), catalog, rng=rng(seed)))
        assert all(s.dish.diet_rank >= 1 for s in veg.slots)


def test_allergens_and_excluded_dishes(catalog):
    tiramisu = next(d.id for d in catalog.dishes if d.name == "Tiramisù")
    menu = expect_menu(
        generate_menu(
            settings(cuisine="italian", excluded_allergens=frozenset({"milk"}), excluded_dishes=frozenset({tiramisu}), max_budget=Decimal(60)),
            catalog,
            rng=rng(3),
        )
    )
    assert not any("milk" in s.dish.allergens for s in menu.slots)
    assert tiramisu not in {s.dish.id for s in menu.slots}


def test_incomplete_allergen_info_is_never_treated_as_allergen_free(catalog):
    penne = next(d for d in catalog.dishes if d.name == "Penne Arrabbiata")
    broken = dataclasses.replace(penne, allergen_info_complete=False)
    patched = type(catalog)(catalog.restaurants, [broken if d.id == penne.id else d for d in catalog.dishes])
    s = settings(cuisine="italian", diet="vegan", excluded_allergens=frozenset({"milk"}), max_budget=Decimal(60))
    result = generate_menu(s, patched)
    assert isinstance(result, Failure) and result.reason == "missing-course"
    # Ohne Allergenfilter bleibt das Gericht erlaubt.
    assert isinstance(generate_menu(dataclasses.replace(s, excluded_allergens=frozenset()), patched), Menu)


def test_nothing_is_invented_when_budget_is_too_low(catalog):
    result = generate_menu(settings(cuisine="italian", max_budget=Decimal(10)), catalog)
    assert isinstance(result, Failure) and result.reason == "budget"
    assert "günstigste" in result.message and result.suggestions


def test_unknown_cuisine_reports_no_restaurant(catalog):
    assert generate_menu(settings(cuisine="atlantis"), catalog).reason == "no-restaurant"


def test_locked_courses_and_restaurant_survive_regeneration(catalog):
    first = expect_menu(generate_menu(settings(max_budget=Decimal(60)), catalog, rng=rng(7)))
    locked_slots = tuple(dataclasses.replace(s, locked=True) if s.course == "main" else s for s in first.slots)
    current = Menu(first.restaurant, locked_slots)
    main_id = next(s.dish.id for s in locked_slots if s.course == "main")
    for seed in range(15):
        nxt = expect_menu(generate_menu(settings(max_budget=Decimal(60)), catalog, rng=rng(seed), current=current))
        assert nxt.restaurant == first.restaurant
        assert next(s for s in nxt.slots if s.course == "main").dish.id == main_id


def test_regeneration_prefers_a_different_combination(catalog):
    s = settings(cuisine="italian", max_budget=Decimal(60))
    first = expect_menu(generate_menu(s, catalog, rng=rng(1)))
    ids = [d.dish.id for d in first.slots]
    for seed in range(10):
        nxt = expect_menu(generate_menu(s, catalog, rng=rng(seed), current=first))
        assert [d.dish.id for d in nxt.slots] != ids


def test_swap_changes_only_the_chosen_course(catalog):
    s = settings(cuisine="indian", max_budget=Decimal(60))
    menu = expect_menu(generate_menu(s, catalog, rng=rng(5)))
    swapped = expect_menu(swap_course(menu, "main", s, catalog, rng=rng(9)))
    before = {x.course: x.dish.id for x in menu.slots}
    after = {x.course: x.dish.id for x in swapped.slots}
    assert after["main"] != before["main"]
    assert {c: i for c, i in after.items() if c != "main"} == {c: i for c, i in before.items() if c != "main"}
    assert swapped.total <= 60


def test_swap_without_alternative_reports_failure(catalog):
    vegan = settings(cuisine="italian", diet="vegan", max_budget=Decimal(60))
    menu = expect_menu(generate_menu(vegan, catalog, rng=rng(2)))
    assert next(s for s in menu.slots if s.course == "main").dish.name == "Penne Arrabbiata"
    result = swap_course(menu, "main", vegan, catalog)
    assert isinstance(result, Failure) and result.reason == "no-alternative"


def test_validate_menu_flags_changes(catalog):
    s = settings(max_budget=Decimal(60))
    menu = expect_menu(generate_menu(s, catalog, rng=rng(4)))
    assert validate_menu(menu, s) == []
    assert validate_menu(menu, dataclasses.replace(s, max_budget=Decimal(5)))


def test_suggestions_use_distinct_cuisines_and_restaurants(catalog):
    for seed in range(15):
        suggestions = suggest_menus(catalog, count=3, rng=rng(seed))
        assert len(suggestions) == 3
        assert len({c for c, _ in suggestions}) == 3
        assert len({m.restaurant for _, m in suggestions}) == 3


def test_dishes_with_required_groups_use_their_default_in_menus(catalog):
    salami = next(d for d in catalog.dishes if d.name == "Pizza Salami")
    assert salami.orderable and salami.price == Decimal("11.90")  # Grundpreis + Standardoption (0 €)
    seen = False
    for seed in range(300):
        menu = generate_menu(settings(cuisine="italian", max_budget=Decimal(60)), catalog, rng=rng(seed))
        assert isinstance(menu, Menu)
        seen = seen or any(s.dish.id == salami.id for s in menu.slots)
    assert seen, "Pizza Salami wird vom Generator vorgeschlagen"


def test_dishes_without_default_choice_are_never_suggested(seeded):
    from catalog.models import ProductOption

    ProductOption.objects.filter(code="klein-26-cm").update(is_default=False)
    catalog = load_catalog()
    salami = next(d for d in catalog.dishes if d.name == "Pizza Salami")
    assert salami.orderable is False
    for seed in range(100):
        menu = generate_menu(settings(cuisine="italian", max_budget=Decimal(60)), catalog, rng=rng(seed))
        assert all(s.dish.id != salami.id for s in menu.slots)
