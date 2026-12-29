from django.conf import settings
from django.db import models


class Restaurant(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="restaurants",
        help_text="Benutzer mit Rolle „Restaurant“, der dieses Restaurant verwaltet.",
    )
    name = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    address = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    # Für die Kartenansicht; leer = Restaurant erscheint nur in der Liste.
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    cuisines = models.ManyToManyField("catalog.Cuisine", through="RestaurantCuisine", related_name="restaurants")

    # Gepflegte Werte: Es gibt kein Review-Modell, aus dem sie sich berechnen ließen.
    rating = models.DecimalField(max_digits=2, decimal_places=1, default=0)
    review_count = models.PositiveIntegerField(default=0)

    delivery_fee = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    min_order = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    eta_min = models.PositiveSmallIntegerField(default=30)
    eta_max = models.PositiveSmallIntegerField(default=45)

    image = models.ImageField(upload_to="restaurants/", blank=True)
    hue = models.PositiveSmallIntegerField(default=20)
    emoji = models.CharField(max_length=8, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-rating", "name"]

    def __str__(self) -> str:
        return self.name


class RestaurantCuisine(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE)
    cuisine = models.ForeignKey("catalog.Cuisine", on_delete=models.CASCADE)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["restaurant", "cuisine"], name="unique_restaurant_cuisine")]

    def __str__(self) -> str:
        return f"{self.restaurant} – {self.cuisine}"


class OpeningHours(models.Model):
    class Weekday(models.IntegerChoices):
        MONDAY = 0, "Montag"
        TUESDAY = 1, "Dienstag"
        WEDNESDAY = 2, "Mittwoch"
        THURSDAY = 3, "Donnerstag"
        FRIDAY = 4, "Freitag"
        SATURDAY = 5, "Samstag"
        SUNDAY = 6, "Sonntag"

    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name="opening_hours")
    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices)
    # Beide leer = Ruhetag.
    opens = models.TimeField(null=True, blank=True)
    closes = models.TimeField(null=True, blank=True)

    class Meta:
        ordering = ["restaurant", "weekday"]
        verbose_name_plural = "opening hours"
        constraints = [models.UniqueConstraint(fields=["restaurant", "weekday"], name="unique_hours_per_day")]

    def __str__(self) -> str:
        return f"{self.restaurant} {self.get_weekday_display()}"
