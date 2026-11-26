"""Darstellung des Benutzer-Modells im Django-Admin (/admin/)."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .forms import AdminUserChangeForm, AdminUserCreationForm
from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    """
    Wir erben vom eingebauten UserAdmin (Passwort-Ändern-Link, Rechteverwaltung ...)
    und ersetzen überall `username` durch `email`.
    """

    form = AdminUserChangeForm
    add_form = AdminUserCreationForm

    # Spalten in der Übersichtsliste
    list_display = ("email", "first_name", "last_name", "rolle", "is_active", "is_staff", "date_joined")
    # Filter in der rechten Seitenleiste
    list_filter = ("rolle", "is_active", "is_staff", "is_superuser")
    # Suchfeld durchsucht diese Felder
    search_fields = ("email", "first_name", "last_name")
    ordering = ("email",)

    # Aufbau der Bearbeiten-Seite (Abschnitte mit Feldern)
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Persönliche Daten", {"fields": ("first_name", "last_name", "rolle")}),
        (
            "Berechtigungen",
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
        ("Wichtige Daten", {"fields": ("last_login", "date_joined")}),
    )

    # Aufbau der Hinzufügen-Seite
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "rolle", "password1", "password2"),
            },
        ),
    )
