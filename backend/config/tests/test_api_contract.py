"""API-Vertrag: Das OpenAPI-Schema lässt sich fehlerfrei erzeugen und beschreibt alle Endpunkte."""

import pytest
from django.core.management import call_command

pytestmark = pytest.mark.django_db

REQUIRED_PATHS = [
    "/api/v1/auth/register/",
    "/api/v1/auth/token/",
    "/api/v1/auth/token/refresh/",
    "/api/v1/auth/me/",
    "/api/v1/restaurants/",
    "/api/v1/menu-items/",
    "/api/v1/menu-generator/generate/",
    "/api/v1/menu-generator/swap/",
    "/api/v1/cart/quote/",
    "/api/v1/orders/",
    "/api/v1/orders/{reference}/status/",
    "/api/v1/favorites/sync/",
    "/api/v1/manage/restaurants/",
    "/api/v1/manage/users/",
]


def test_schema_is_valid_and_has_no_errors(tmp_path, capsys):
    target = tmp_path / "schema.yml"
    call_command("spectacular", "--validate", "--file", str(target), stderr=None)
    err = capsys.readouterr().err
    assert "Error [" not in err, err
    assert target.read_text(encoding="utf-8").startswith("openapi:")


def test_schema_endpoint_describes_every_important_route(api):
    response = api.get("/api/schema/", {"format": "json"})
    assert response.status_code == 200
    paths = response.json()["paths"]
    missing = [p for p in REQUIRED_PATHS if p not in paths]
    assert not missing, missing


def test_swagger_ui_is_served(api):
    assert api.get("/api/docs/").status_code == 200
