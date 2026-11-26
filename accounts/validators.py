"""Wiederverwendbare Prüfregeln (Validatoren), die mehrere Apps nutzen."""

from django.core.validators import RegexValidator

# Deutsche Postleitzahl: genau 5 Ziffern (führende Null erlaubt, z. B. 01067 Dresden).
# Deshalb speichern wir die PLZ als Text, nicht als Zahl – sonst ginge die 0 verloren.
plz_validator = RegexValidator(
    regex=r"^\d{5}$",
    message="Bitte eine gültige deutsche Postleitzahl mit 5 Ziffern eingeben.",
)
