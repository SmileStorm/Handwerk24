"""
Benutzer-Modell des Marktplatzes.

Wir verwenden ein EIGENES User-Modell statt Djangos Standard-User. Das muss man
gleich am Projektanfang festlegen (AUTH_USER_MODEL in settings.py), ein späterer
Wechsel ist sehr aufwendig.

Besonderheiten:
- Login per E-Mail-Adresse statt Benutzername.
- Jedes Konto hat genau EINE Rolle: Kunde, privater Anbieter oder gewerblicher Anbieter.
"""

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    """
    Manager = die Klasse hinter `User.objects`. Sie legt neue Benutzer an.

    Der Standard-Manager von Django erwartet einen Benutzernamen. Weil wir keinen
    haben, schreiben wir die beiden Anlege-Methoden selbst.
    """

    # Damit der Manager auch in Migrationen verfügbar ist
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        """Gemeinsame Logik für normale Benutzer und Superuser."""
        if not email:
            raise ValueError("Eine E-Mail-Adresse ist Pflicht.")
        # Domain-Teil der E-Mail in Kleinbuchstaben (Max@Beispiel.DE -> Max@beispiel.de)
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        # Passwort wird NIE im Klartext gespeichert, sondern gehasht
        # (Hash = nicht umkehrbare "Prüfsumme" des Passworts).
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        """Normalen Benutzer anlegen."""
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        """Administrator anlegen (z. B. über `python manage.py createsuperuser`)."""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Ein Superuser muss is_staff=True haben.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Ein Superuser muss is_superuser=True haben.")
        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Ein Konto auf dem Marktplatz."""

    class Rolle(models.TextChoices):
        """
        Mögliche Rollen. TextChoices = feste Auswahlliste:
        links der Wert in der Datenbank, rechts der angezeigte Text.
        """

        KUNDE = "kunde", "Kunde"
        ANBIETER_PRIVAT = "anbieter_privat", "Privater Anbieter"
        ANBIETER_GEWERBLICH = "anbieter_gewerblich", "Gewerblicher Anbieter"

    # Benutzername-Feld aus AbstractUser entfernen – wir nutzen die E-Mail
    username = None
    email = models.EmailField("E-Mail-Adresse", unique=True)

    rolle = models.CharField(
        "Rolle",
        max_length=20,
        choices=Rolle.choices,
        default=Rolle.KUNDE,
    )

    # Dieses Feld dient als Login-Name
    USERNAME_FIELD = "email"
    # Zusätzliche Pflichtfelder bei `createsuperuser` (E-Mail und Passwort sind automatisch dabei)
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        verbose_name = "Benutzer"
        verbose_name_plural = "Benutzer"

    def __str__(self):
        return self.email

    # --- Bequeme Abfragen der Rolle, z. B. in Templates: {% if user.ist_anbieter %} ---

    @property
    def ist_kunde(self):
        return self.rolle == self.Rolle.KUNDE

    @property
    def ist_anbieter(self):
        """True für private UND gewerbliche Anbieter."""
        return self.rolle in (self.Rolle.ANBIETER_PRIVAT, self.Rolle.ANBIETER_GEWERBLICH)

    @property
    def ist_gewerblich(self):
        return self.rolle == self.Rolle.ANBIETER_GEWERBLICH
