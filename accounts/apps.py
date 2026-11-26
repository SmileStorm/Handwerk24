from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Konfiguration der App 'accounts' (Benutzerkonten)."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"
    verbose_name = "Benutzerkonten"  # Überschrift im Admin
