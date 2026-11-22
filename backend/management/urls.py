from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    ManagedCategoryViewSet,
    ManagedCuisineViewSet,
    ManagedMenuItemViewSet,
    ManagedRestaurantViewSet,
    ManagedUserViewSet,
    StatsView,
)

router = DefaultRouter()
router.register("manage/restaurants", ManagedRestaurantViewSet, basename="manage-restaurant")
router.register("manage/menu-items", ManagedMenuItemViewSet, basename="manage-menu-item")
router.register("manage/users", ManagedUserViewSet, basename="manage-user")
router.register("manage/cuisines", ManagedCuisineViewSet, basename="manage-cuisine")
router.register("manage/categories", ManagedCategoryViewSet, basename="manage-category")

urlpatterns = [
    path("manage/stats/", StatsView.as_view(), name="manage-stats"),
    *router.urls,
]
