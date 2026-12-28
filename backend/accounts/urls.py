from django.urls import path
from rest_framework.routers import DefaultRouter

from .browser_state import BrowserStateView
from .views import AddressViewSet, CsrfView, HealthView, LoginView, LogoutView, MeView, RefreshView, RegisterView

router = DefaultRouter()
router.register("addresses", AddressViewSet, basename="address")

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/token/", LoginView.as_view(), name="token"),
    path("auth/token/refresh/", RefreshView.as_view(), name="token-refresh"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/csrf/", CsrfView.as_view(), name="csrf"),
    path("session/state/", BrowserStateView.as_view(), name="browser-state"),
    path("auth/me/", MeView.as_view(), name="me"),
    *router.urls,
]
