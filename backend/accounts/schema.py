"""Beschreibt die Anmeldung im OpenAPI-Schema: Cookie (Browser) oder Bearer-Header (API-Clients)."""

from django.conf import settings
from drf_spectacular.extensions import OpenApiAuthenticationExtension


class CookieJWTScheme(OpenApiAuthenticationExtension):
    target_class = "accounts.authentication.CookieJWTAuthentication"
    name = ["cookieAuth", "bearerAuth"]

    def get_security_definition(self, auto_schema):
        return [
            {
                "type": "apiKey",
                "in": "cookie",
                "name": settings.AUTH_COOKIE_ACCESS,
                "description": "httpOnly-Cookie, das `POST /auth/token/` setzt. Ändernde Anfragen brauchen zusätzlich den Header `X-CSRFToken` (Token von `GET /auth/csrf/`).",
            },
            {"type": "http", "scheme": "bearer", "bearerFormat": "JWT", "description": "Alternative für API-Clients ohne Browser."},
        ]

    def get_security_requirement(self, auto_schema):
        # Entweder Cookie oder Bearer-Header (nicht beides zugleich)
        return [{"cookieAuth": []}, {"bearerAuth": []}]
