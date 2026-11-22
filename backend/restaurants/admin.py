from django.contrib import admin

from .models import OpeningHours, Restaurant, RestaurantCuisine


class RestaurantCuisineInline(admin.TabularInline):
    model = RestaurantCuisine
    extra = 1


class OpeningHoursInline(admin.TabularInline):
    model = OpeningHours
    extra = 0


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ("name", "rating", "delivery_fee", "min_order", "is_active", "owner")
    list_filter = ("is_active",)
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}
    inlines = [RestaurantCuisineInline, OpeningHoursInline]
