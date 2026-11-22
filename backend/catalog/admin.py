from django.contrib import admin

from .models import Allergen, Cuisine, DietaryType, MenuCategory, MenuItem, ProductOption

admin.site.register([Cuisine, Allergen, DietaryType, MenuCategory])


class ProductOptionInline(admin.TabularInline):
    model = ProductOption
    extra = 0


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ("name", "restaurant", "category", "dietary_type", "price", "is_available")
    list_filter = ("restaurant", "category", "dietary_type", "is_available")
    search_fields = ("name",)
    filter_horizontal = ("allergens",)
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductOptionInline]
