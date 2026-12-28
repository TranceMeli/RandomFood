"""Setzt und löscht die Anmelde-Cookies."""

from django.conf import settings
from rest_framework_simplejwt.settings import api_settings


def _flags() -> dict:
    return {"secure": settings.AUTH_COOKIE_SECURE, "samesite": settings.AUTH_COOKIE_SAMESITE, "domain": settings.AUTH_COOKIE_DOMAIN}


def set_auth_cookies(response, access: str, refresh: str | None) -> None:
    """Zugriffs- und Refresh-Token als httpOnly-Cookies; dazu ein lesbarer Hinweis ohne Geheimnis.

    Das Refresh-Cookie wird nur an die Anmelde-Endpunkte geschickt (Pfad), das Zugriffs-Cookie nur an die API.
    """
    response.set_cookie(
        settings.AUTH_COOKIE_ACCESS,
        access,
        max_age=int(api_settings.ACCESS_TOKEN_LIFETIME.total_seconds()),
        path="/api/",
        httponly=True,
        **_flags(),
    )
    if refresh:
        lifetime = int(api_settings.REFRESH_TOKEN_LIFETIME.total_seconds())
        response.set_cookie(settings.AUTH_COOKIE_REFRESH, refresh, max_age=lifetime, path="/api/v1/auth/", httponly=True, **_flags())
        # Das Frontend erkennt daran, ob es sich lohnt, das Profil zu laden (HttpOnly-Cookies sind für JS unsichtbar).
        response.set_cookie(settings.AUTH_COOKIE_SESSION, "1", max_age=lifetime, path="/", httponly=False, **_flags())


def clear_auth_cookies(response) -> None:
    flags = {"samesite": settings.AUTH_COOKIE_SAMESITE, "domain": settings.AUTH_COOKIE_DOMAIN}
    response.delete_cookie(settings.AUTH_COOKIE_ACCESS, path="/api/", **flags)
    response.delete_cookie(settings.AUTH_COOKIE_REFRESH, path="/api/v1/auth/", **flags)
    response.delete_cookie(settings.AUTH_COOKIE_SESSION, path="/", **flags)
