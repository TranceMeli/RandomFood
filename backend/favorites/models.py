from django.conf import settings
from django.db import models


class Favorite(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorites")
    menu_item = models.ForeignKey("catalog.MenuItem", on_delete=models.CASCADE, related_name="favorited_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["user", "menu_item"], name="unique_favorite_per_user_item")]

    def __str__(self) -> str:
        return f"{self.user} ♥ {self.menu_item}"
