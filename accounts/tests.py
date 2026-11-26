"""
Tests für das Benutzer-Modell.

Ausführen mit:  python manage.py test
Django legt dafür eine eigene, leere Test-Datenbank an – die echten Daten bleiben unberührt.
"""

from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class UserModelTests(TestCase):
    def test_eigenes_user_modell_ist_aktiv(self):
        """settings.AUTH_USER_MODEL zeigt wirklich auf unser Modell."""
        self.assertEqual(User._meta.label, "accounts.User")

    def test_kunde_anlegen(self):
        user = User.objects.create_user(email="kunde@beispiel.de", password="sicheresPasswort123")
        self.assertEqual(user.rolle, User.Rolle.KUNDE)  # Standardrolle
        self.assertTrue(user.ist_kunde)
        self.assertFalse(user.ist_anbieter)
        self.assertFalse(user.is_staff)

    def test_anbieter_rollen(self):
        privat = User.objects.create_user(
            email="privat@beispiel.de", password="x", rolle=User.Rolle.ANBIETER_PRIVAT
        )
        gewerblich = User.objects.create_user(
            email="firma@beispiel.de", password="x", rolle=User.Rolle.ANBIETER_GEWERBLICH
        )
        self.assertTrue(privat.ist_anbieter)
        self.assertFalse(privat.ist_gewerblich)
        self.assertTrue(gewerblich.ist_anbieter)
        self.assertTrue(gewerblich.ist_gewerblich)

    def test_passwort_wird_gehasht(self):
        """Das Passwort darf nie im Klartext in der Datenbank stehen."""
        user = User.objects.create_user(email="a@beispiel.de", password="geheim12345")
        self.assertNotEqual(user.password, "geheim12345")
        self.assertTrue(user.check_password("geheim12345"))

    def test_login_mit_email(self):
        User.objects.create_user(email="login@beispiel.de", password="geheim12345")
        self.assertIsNotNone(authenticate(email="login@beispiel.de", password="geheim12345"))
        self.assertIsNone(authenticate(email="login@beispiel.de", password="falsch"))

    def test_email_domain_wird_normalisiert(self):
        user = User.objects.create_user(email="Max@BEISPIEL.DE", password="x")
        self.assertEqual(user.email, "Max@beispiel.de")

    def test_email_ist_pflicht(self):
        with self.assertRaises(ValueError):
            User.objects.create_user(email="", password="x")

    def test_email_ist_eindeutig(self):
        User.objects.create_user(email="doppelt@beispiel.de", password="x")
        with self.assertRaises(IntegrityError):
            User.objects.create_user(email="doppelt@beispiel.de", password="x")

    def test_superuser_anlegen(self):
        admin = User.objects.create_superuser(email="admin@beispiel.de", password="x")
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)


class UserAdminTests(TestCase):
    """Prüft, dass die Admin-Seiten für Benutzer fehlerfrei laden."""

    def setUp(self):
        # setUp läuft vor JEDEM einzelnen Test
        self.admin = User.objects.create_superuser(email="admin@beispiel.de", password="x")
        self.client.force_login(self.admin)

    def test_benutzerliste_laedt(self):
        response = self.client.get(reverse("admin:accounts_user_changelist"))
        self.assertEqual(response.status_code, 200)

    def test_benutzer_hinzufuegen_seite_laedt(self):
        response = self.client.get(reverse("admin:accounts_user_add"))
        self.assertEqual(response.status_code, 200)

    def test_benutzer_ueber_admin_anlegen(self):
        response = self.client.post(
            reverse("admin:accounts_user_add"),
            {
                "email": "neu@beispiel.de",
                "rolle": User.Rolle.ANBIETER_PRIVAT,
                "usable_password": "true",
                "password1": "SehrSicher!2026",
                "password2": "SehrSicher!2026",
            },
        )
        # Nach erfolgreichem Speichern leitet der Admin weiter (Statuscode 302)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(email="neu@beispiel.de").exists())

    def test_benutzer_bearbeiten_seite_laedt(self):
        response = self.client.get(reverse("admin:accounts_user_change", args=[self.admin.pk]))
        self.assertEqual(response.status_code, 200)
