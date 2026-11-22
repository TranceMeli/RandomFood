import pytest

from catalog.models import MenuItem
from restaurants.models import Restaurant

pytestmark = pytest.mark.django_db

FAV = "/api/v1/favorites/"


def pk(name: str, restaurant: str = "bella-italia") -> int:
    return MenuItem.objects.get(restaurant__slug=restaurant, name=name).pk


def test_favorites_require_login(api, seeded):
    assert api.get(FAV).status_code == 401
    assert api.post(FAV, {"dish": 1}, format="json").status_code == 401
    assert api.post(FAV + "sync/", {"dishes": [1]}, format="json").status_code == 401
    assert api.delete(FAV + "1/").status_code == 401


def test_add_list_and_remove(auth, seeded):
    lasagne = pk("Lasagne")
    assert auth.post(FAV, {"dish": lasagne}, format="json").status_code == 201
    assert auth.post(FAV, {"dish": lasagne}, format="json").status_code == 200  # idempotent
    assert auth.get(FAV).json() == {"dishes": [lasagne]}
    assert auth.delete(f"{FAV}{lasagne}/").status_code == 204
    assert auth.delete(f"{FAV}{lasagne}/").status_code == 204  # auch beim zweiten Mal
    assert auth.get(FAV).json() == {"dishes": []}


@pytest.mark.parametrize("value", [None, "abc", 0, -1, 999999])
def test_unknown_or_invalid_dishes_are_rejected(auth, seeded, value):
    assert auth.post(FAV, {"dish": value}, format="json").status_code == 400


def test_dishes_of_inactive_restaurants_cannot_be_favorited(auth, seeded):
    dish = pk("Lasagne")
    Restaurant.objects.filter(slug="bella-italia").update(is_active=False)
    assert auth.post(FAV, {"dish": dish}, format="json").status_code == 400


def test_favorites_are_private(auth, seeded, other_customer, client_for):
    auth.post(FAV, {"dish": pk("Lasagne")}, format="json")
    other = client_for(other_customer)
    assert other.get(FAV).json() == {"dishes": []}
    other.delete(f"{FAV}{pk('Lasagne')}/")  # darf fremde Favoriten nicht entfernen
    assert auth.get(FAV).json() == {"dishes": [pk("Lasagne")]}


def test_sync_merges_local_favorites_and_ignores_garbage(auth, seeded):
    a, b = pk("Lasagne"), pk("Tiramisù")
    auth.post(FAV, {"dish": a}, format="json")
    response = auth.post(FAV + "sync/", {"dishes": [a, b, 999999, "x", "7"]}, format="json")
    assert response.status_code == 200
    ids = response.json()["dishes"]
    assert a in ids and b in ids and 999999 not in ids
    assert len(ids) == len(set(ids))


def test_sync_rejects_non_lists(auth, seeded):
    assert auth.post(FAV + "sync/", {"dishes": "alles"}, format="json").status_code == 400


def test_favorite_limit(auth, seeded, monkeypatch):
    import favorites.views as views

    monkeypatch.setattr(views, "MAX_FAVORITES", 1)
    assert auth.post(FAV, {"dish": pk("Lasagne")}, format="json").status_code == 201
    assert auth.post(FAV, {"dish": pk("Tiramisù")}, format="json").status_code == 400
