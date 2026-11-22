from django.db import models


class Cuisine(models.Model):
    """Küchenrichtung (Italienisch, Asiatisch, …). Neue Küchen sind einfach neue Zeilen."""

    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=60, unique=True)
    emoji = models.CharField(max_length=8, blank=True)
    hue = models.PositiveSmallIntegerField(default=20, help_text="Farbton 0–360 für Platzhalterbilder")
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "name"]

    def __str__(self) -> str:
        return self.name


class Allergen(models.Model):
    code = models.SlugField(unique=True)
    name = models.CharField(max_length=60)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class DietaryType(models.Model):
    """omnivore < vegetarian < vegan. `rank` ermöglicht den Vergleich im Generator."""

    code = models.SlugField(unique=True)
    name = models.CharField(max_length=60)
    rank = models.PositiveSmallIntegerField(unique=True)

    class Meta:
        ordering = ["rank"]

    def __str__(self) -> str:
        return self.name


class MenuCategory(models.Model):
    """Menügang: Vorspeise, Suppe/Zwischengang, Hauptgang, Dessert."""

    code = models.SlugField(unique=True)
    name = models.CharField(max_length=60)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order"]
        verbose_name_plural = "menu categories"

    def __str__(self) -> str:
        return self.name


class MenuItem(models.Model):
    restaurant = models.ForeignKey("restaurants.Restaurant", on_delete=models.CASCADE, related_name="menu_items")
    category = models.ForeignKey(MenuCategory, on_delete=models.PROTECT, related_name="items")
    dietary_type = models.ForeignKey(DietaryType, on_delete=models.PROTECT, related_name="items")
    allergens = models.ManyToManyField(Allergen, blank=True, related_name="items")
    # Nur wenn True, sind die hinterlegten Allergene vollständig geprüft.
    # Sonst darf die UI keine Allergenfreiheit behaupten.
    allergen_info_complete = models.BooleanField(default=False)

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=7, decimal_places=2)
    image = models.ImageField(upload_to="menu_items/", blank=True)
    is_available = models.BooleanField(default=True)
    is_popular = models.BooleanField(default=False)

    class Meta:
        ordering = ["restaurant", "category__sort_order", "name"]
        constraints = [
            models.UniqueConstraint(fields=["restaurant", "slug"], name="unique_item_slug_per_restaurant"),
            models.CheckConstraint(condition=models.Q(price__gte=0), name="menu_item_price_non_negative"),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.restaurant})"


class OptionGroup(models.Model):
    """Auswahlgruppe eines Gerichts, z. B. „Größe“ (Pflicht, genau eine) oder „Extras“ (optional, bis zu 3)."""

    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, related_name="option_groups")
    name = models.CharField(max_length=60)
    # 0 = optional, ≥ 1 = Pflichtauswahl mit mindestens so vielen Optionen.
    min_select = models.PositiveSmallIntegerField(default=0)
    max_select = models.PositiveSmallIntegerField(default=1)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(max_select__gte=1) & models.Q(max_select__gte=models.F("min_select")),
                name="option_group_select_range",
            )
        ]

    @property
    def required(self) -> bool:
        return self.min_select >= 1

    def __str__(self) -> str:
        return f"{self.name} ({self.menu_item})"


class ProductOption(models.Model):
    """Option innerhalb einer Gruppe, z. B. „Extra Käse“ (+1,50 €). Preise sind Aufschläge auf den Gerichtpreis."""

    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, related_name="options")
    group = models.ForeignKey(OptionGroup, on_delete=models.CASCADE, related_name="options")
    code = models.SlugField()
    name = models.CharField(max_length=80)
    price = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    # Vorauswahl: Menüs (aus dem Generator) enthalten bei Pflichtgruppen die Standardoption.
    is_default = models.BooleanField(default=False)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]
        constraints = [
            models.UniqueConstraint(fields=["menu_item", "code"], name="unique_option_code_per_item"),
            models.CheckConstraint(condition=models.Q(price__gte=0), name="product_option_price_non_negative"),
        ]

    def __str__(self) -> str:
        return f"{self.name} (+{self.price})"
