from django.urls import path

from .views import FavoriteDetailView, FavoritesSyncView, FavoritesView

urlpatterns = [
    path("favorites/", FavoritesView.as_view(), name="favorites"),
    path("favorites/sync/", FavoritesSyncView.as_view(), name="favorites-sync"),
    path("favorites/<int:dish_id>/", FavoriteDetailView.as_view(), name="favorite-detail"),
]
