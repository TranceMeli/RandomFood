from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import GenerateView, SavedMenuViewSet, SuggestionsView, SwapView, ValidateView

router = DefaultRouter()
router.register("saved-menus", SavedMenuViewSet, basename="saved-menu")

urlpatterns = [
    path("menu-generator/generate/", GenerateView.as_view(), name="generate-menu"),
    path("menu-generator/swap/", SwapView.as_view(), name="swap-course"),
    path("menu-generator/validate/", ValidateView.as_view(), name="validate-menu"),
    path("menu-generator/suggestions/", SuggestionsView.as_view(), name="menu-suggestions"),
    *router.urls,
]
