from django.conf import settings
from django.db import models


class GeneratedMenu(models.Model):
    """Persistiertes Menü (aktuell nur beim Speichern). Preise sind Snapshots zum Speicherzeitpunkt."""

    restaurant = models.ForeignKey("restaurants.Restaurant", on_delete=models.PROTECT, related_name="generated_menus")
    total_price = models.DecimalField(max_digits=8, decimal_places=2)
    settings = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"Menü #{self.pk} ({self.restaurant})"


class GeneratedMenuItem(models.Model):
    menu = models.ForeignKey(GeneratedMenu, on_delete=models.CASCADE, related_name="items")
    # Das Gericht kann später aus dem Katalog verschwinden; der Snapshot bleibt erhalten.
    menu_item = models.ForeignKey("catalog.MenuItem", null=True, on_delete=models.SET_NULL, related_name="+")
    course = models.CharField(max_length=20)
    position = models.PositiveSmallIntegerField()
    name = models.CharField(max_length=120)
    price = models.DecimalField(max_digits=7, decimal_places=2)

    class Meta:
        ordering = ["menu", "position"]
        constraints = [models.UniqueConstraint(fields=["menu", "course"], name="unique_course_per_menu")]


class SavedMenu(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_menus")
    menu = models.OneToOneField(GeneratedMenu, on_delete=models.CASCADE, related_name="saved")
    name = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.name or f"Gespeichertes Menü #{self.pk}"
