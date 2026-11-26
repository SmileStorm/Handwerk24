"""
Formulare für den Admin-Bereich.

Djangos eingebaute Admin-Formulare erwarten ein Feld `username`. Unser User
hat keins, deshalb passen wir die Formulare auf die E-Mail-Adresse an.
"""

from django.contrib.auth.forms import UserChangeForm, UserCreationForm

from .models import User


class AdminUserCreationForm(UserCreationForm):
    """Formular 'Benutzer hinzufügen' im Admin."""

    class Meta:
        model = User
        fields = ("email", "rolle")


class AdminUserChangeForm(UserChangeForm):
    """Formular 'Benutzer ändern' im Admin."""

    class Meta:
        model = User
        fields = "__all__"
