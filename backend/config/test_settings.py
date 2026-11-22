from .settings import *  # noqa: F401,F403

# Schneller Hasher nur für Tests; die echten Einstellungen bleiben unverändert.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
