from django.apps import AppConfig


class MarktplatzConfig(AppConfig):
    """Konfiguration der App 'marktplatz' (Kategorien, Aufträge, Angebote, Bewertungen)."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "marktplatz"
    verbose_name = "Marktplatz"  # Überschrift im Admin
