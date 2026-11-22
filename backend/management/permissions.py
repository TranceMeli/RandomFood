"""Zentrale Rechte für die Verwaltungs-API.

Gesteuert wird über Querysets: Wer ein Objekt nicht verwalten darf, bekommt 404 statt 403,
damit die Existenz fremder Daten nicht verraten wird.
"""

from rest_framework import permissions

from accounts.models import UserRole
from restaurants.models import Restaurant


def is_admin(user) -> bool:
    """Administrator ist, wer die Rolle `admin` hat oder Django-Superuser ist."""
    return bool(user and user.is_authenticated and (user.is_superuser or user.role == UserRole.ADMIN))


def is_restaurant_staff(user) -> bool:
    """Restaurant-Konten und Administratoren dürfen das Dashboard benutzen."""
    return bool(user and user.is_authenticated and (is_admin(user) or user.role == UserRole.RESTAURANT))


def owned_restaurants(user):
    """Restaurants, die `user` verwalten darf (Admin: alle)."""
    if is_admin(user):
        return Restaurant.objects.all()
    if is_restaurant_staff(user):
        return Restaurant.objects.filter(owner=user)
    return Restaurant.objects.none()


class IsRestaurantStaff(permissions.BasePermission):
    message = "Dafür brauchst du ein Restaurant-Konto."

    def has_permission(self, request, view):
        return is_restaurant_staff(request.user)


class IsAdminUser(permissions.BasePermission):
    message = "Dafür brauchst du Administratorrechte."

    def has_permission(self, request, view):
        return is_admin(request.user)
