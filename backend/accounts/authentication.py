"""Anmeldung über httpOnly-Cookies mit CSRF-Schutz.

Die Tokens liegen ausschließlich in Cookies, die JavaScript nicht lesen kann (`HttpOnly`). Damit kann
ein eingeschleustes Skript (XSS) sie nicht stehlen, anders als aus `localStorage`. Weil Browser Cookies
automatisch mitschicken, braucht jede ändernde Anfrage zusätzlich ein CSRF-Token (Header `X-CSRFToken`).
"""

from django.conf import settings
from rest_framework import exceptions
from rest_framework.authentication import CSRFCheck
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import TokenError


def enforce_csrf(request) -> None:
    """Prüft das CSRF-Token wie Djangos Middleware; für sichere Methoden (GET, HEAD, OPTIONS) ist nichts zu tun."""
    check = CSRFCheck(lambda _request: None)
    check.process_request(request)
    reason = check.process_view(request, None, (), {})
    if reason:
        raise exceptions.PermissionDenied(f"CSRF-Prüfung fehlgeschlagen: {reason}")


class CookieJWTAuthentication(JWTAuthentication):
    """`Authorization: Bearer …` (API-Clients) oder das Zugriffs-Cookie (Browser)."""

    def authenticate(self, request):
        if self.get_header(request) is not None:
            # Einen Bearer-Header hängt kein Browser von selbst an: kein CSRF-Risiko.
            return super().authenticate(request)
        raw = request.COOKIES.get(settings.AUTH_COOKIE_ACCESS)
        if not raw:
            return None
        try:
            validated = self.get_validated_token(raw)
        except (TokenError, exceptions.AuthenticationFailed):
            # Ein abgelaufenes oder ungültiges Cookie macht aus der Anfrage eine anonyme: Öffentliche Seiten
            # funktionieren weiter, geschützte antworten mit 401, und das Frontend erneuert dann das Token.
            return None
        user = self.get_user(validated)
        enforce_csrf(request)
        return user, validated
