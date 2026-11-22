from django.contrib.auth.models import AbstractUser
from django.db import models


class UserRole(models.TextChoices):
    CUSTOMER = "customer", "Kunde"
    RESTAURANT = "restaurant", "Restaurant"
    ADMIN = "admin", "Administrator"


class User(AbstractUser):
    """Eigenes User-Modell von Anfang an, damit es später erweiterbar bleibt."""

    email = models.EmailField("E-Mail", unique=True)
    role = models.CharField(max_length=20, choices=UserRole.choices, default=UserRole.CUSTOMER)
    phone = models.CharField(max_length=30, blank=True)

    def __str__(self) -> str:
        return self.username


class Address(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses")
    label = models.CharField(max_length=40, blank=True, help_text="z. B. Zuhause, Büro")
    street = models.CharField(max_length=120)
    zip_code = models.CharField(max_length=10)
    city = models.CharField(max_length=80)
    note = models.CharField(max_length=200, blank=True)
    is_default = models.BooleanField(default=False)

    class Meta:
        ordering = ["-is_default", "id"]
        verbose_name_plural = "addresses"

    def __str__(self) -> str:
        return f"{self.street}, {self.zip_code} {self.city}"
