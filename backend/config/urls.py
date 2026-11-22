from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter

from catalog.views import AllergenViewSet, CuisineViewSet, MenuItemViewSet
from restaurants.views import RestaurantViewSet

router = DefaultRouter()
router.register("cuisines", CuisineViewSet, basename="cuisine")
router.register("allergens", AllergenViewSet, basename="allergen")
router.register("menu-items", MenuItemViewSet, basename="menu-item")
router.register("restaurants", RestaurantViewSet, basename="restaurant")

api_v1 = [
    path("", include("accounts.urls")),
    path("", include("menu_generator.urls")),
    path("", include("orders.urls")),
    path("", include("favorites.urls")),
    path("", include("management.urls")),
    *router.urls,
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include(api_v1)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
