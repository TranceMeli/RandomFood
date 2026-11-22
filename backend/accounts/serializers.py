from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers
from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer

from .models import Address, UserRole

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", "phone", "role"]
        # Die Rolle darf niemals über die API vom Benutzer selbst geändert werden.
        read_only_fields = ["id", "username", "role"]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, style={"input_type": "password"})

    class Meta:
        model = User
        fields = ["id", "username", "email", "password", "first_name", "last_name"]
        read_only_fields = ["id"]

    def validate_email(self, value: str) -> str:
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Diese E-Mail-Adresse ist bereits registriert.")
        return value

    def validate(self, attrs):
        # Passwortregeln gegen die übrigen Angaben prüfen (Ähnlichkeit zu Benutzername/E-Mail).
        candidate = User(**{k: v for k, v in attrs.items() if k != "password"})
        validate_password(attrs["password"], candidate)
        return attrs

    def create(self, validated_data):
        # Selbstregistrierung erzeugt immer einen Kunden.
        return User.objects.create_user(role=UserRole.CUSTOMER, **validated_data)


class EmailOrUsernameTokenSerializer(TokenObtainPairSerializer):
    """Login mit Benutzername oder E-Mail-Adresse."""

    def validate(self, attrs):
        identifier = attrs.get(self.username_field, "")
        if "@" in identifier:
            match = User.objects.filter(email__iexact=identifier).first()
            if match:
                attrs[self.username_field] = match.get_username()
        return super().validate(attrs)


class SafeTokenRefreshSerializer(TokenRefreshSerializer):
    """Refresh für gelöschte Benutzer liefert 401 statt eines 500er (SimpleJWT lädt den Benutzer bei Rotation)."""

    def validate(self, attrs):
        try:
            return super().validate(attrs)
        except User.DoesNotExist:
            raise InvalidToken("Der Benutzer zu diesem Token existiert nicht mehr.") from None


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = ["id", "label", "street", "zip_code", "city", "note", "is_default"]
        read_only_fields = ["id"]

    def validate_zip_code(self, value: str) -> str:
        if not (value.isdigit() and len(value) == 5):
            raise serializers.ValidationError("Bitte eine 5-stellige Postleitzahl angeben.")
        return value

    @transaction.atomic
    def create(self, validated_data):
        user = self.context["request"].user
        if validated_data.get("is_default"):
            user.addresses.update(is_default=False)
        return Address.objects.create(user=user, **validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        if validated_data.get("is_default"):
            instance.user.addresses.exclude(pk=instance.pk).update(is_default=False)
        return super().update(instance, validated_data)
