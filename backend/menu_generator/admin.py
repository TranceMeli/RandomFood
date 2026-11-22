from django.contrib import admin

from .models import GeneratedMenu, GeneratedMenuItem, SavedMenu


class GeneratedMenuItemInline(admin.TabularInline):
    model = GeneratedMenuItem
    extra = 0


@admin.register(GeneratedMenu)
class GeneratedMenuAdmin(admin.ModelAdmin):
    list_display = ("id", "restaurant", "total_price", "created_at")
    inlines = [GeneratedMenuItemInline]


admin.site.register(SavedMenu)
