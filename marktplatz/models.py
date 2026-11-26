"""
Datenmodell des Marktplatzes.

Ablauf in Kurzform:
  Kunde erstellt AUFTRAG (in einer KATEGORIE, mit PLZ)
  -> Anbieter (mit ANBIETERPROFIL) schicken je ein ANGEBOT
  -> Kunde nimmt ein Angebot an, Auftrag wird "vergeben"
  -> nach Erledigung schreibt der Kunde eine BEWERTUNG über den Anbieter.

Hinweis: `clean()`-Methoden prüfen Regeln, die mehrere Felder betreffen. Django ruft
sie automatisch in Formularen (auch im Admin) auf, NICHT aber bei einem einfachen
`save()` im Code. Die wichtigsten Regeln sichern wir deshalb zusätzlich mit
Datenbank-Constraints ab (Constraint = Regel, die die Datenbank selbst erzwingt).
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from accounts.models import User
from accounts.validators import plz_validator


class Zeitstempel(models.Model):
    """
    Abstrakte Basisklasse: Erzeugt selbst keine Tabelle, vererbt aber die beiden
    Felder an alle Modelle, die von ihr erben. So schreiben wir sie nur einmal.
    """

    erstellt_am = models.DateTimeField("Erstellt am", auto_now_add=True)  # beim Anlegen gesetzt
    aktualisiert_am = models.DateTimeField("Aktualisiert am", auto_now=True)  # bei jedem Speichern

    class Meta:
        abstract = True


# Rollen, die als Anbieter gelten (für Auswahl-Einschränkungen im Admin)
ANBIETER_ROLLEN = [User.Rolle.ANBIETER_PRIVAT, User.Rolle.ANBIETER_GEWERBLICH]


class Kategorie(models.Model):
    """Art der Dienstleistung, z. B. 'Gartenarbeit' oder 'Umzugshilfe'."""

    name = models.CharField("Name", max_length=100, unique=True)
    # Slug = URL-taugliche Form des Namens, z. B. "umzugshilfe" für /kategorie/umzugshilfe/
    slug = models.SlugField("Slug", max_length=100, unique=True)
    beschreibung = models.TextField("Beschreibung", blank=True)
    # Statt Kategorien zu löschen (und damit alte Aufträge zu verlieren) blenden wir sie aus
    aktiv = models.BooleanField("Aktiv", default=True)

    class Meta:
        verbose_name = "Kategorie"
        verbose_name_plural = "Kategorien"
        ordering = ["name"]

    def __str__(self):
        return self.name


class AnbieterProfil(Zeitstempel):
    """Zusatzdaten für Anbieter: wo sie arbeiten, wie weit sie fahren, was sie anbieten."""

    # OneToOne = jeder Benutzer hat höchstens EIN Profil und umgekehrt.
    # CASCADE = wird der Benutzer gelöscht, wird das Profil mitgelöscht.
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="anbieterprofil",  # Zugriff: user.anbieterprofil
        limit_choices_to={"rolle__in": ANBIETER_ROLLEN},  # im Admin nur Anbieter auswählbar
        verbose_name="Benutzer",
    )
    # Nur bei gewerblichen Anbietern Pflicht (siehe clean())
    firmenname = models.CharField("Firmenname", max_length=150, blank=True)
    # Umsatzsteuer-Identifikationsnummer, optional (z. B. Kleinunternehmer haben oft keine)
    ust_idnr = models.CharField("USt-IdNr.", max_length=20, blank=True)
    beschreibung = models.TextField("Über mich / uns", blank=True)
    telefon = models.CharField("Telefon", max_length=30, blank=True)

    # Standort und Einsatzradius (die Umkreissuche kommt in Phase 4)
    plz = models.CharField("PLZ", max_length=5, validators=[plz_validator])
    ort = models.CharField("Ort", max_length=100)
    umkreis_km = models.PositiveSmallIntegerField(
        "Umkreis (km)",
        default=25,
        validators=[MinValueValidator(1), MaxValueValidator(200)],
    )

    # ManyToMany = ein Anbieter hat mehrere Kategorien, eine Kategorie hat mehrere Anbieter
    kategorien = models.ManyToManyField(
        Kategorie,
        related_name="anbieter",
        blank=True,
        verbose_name="Kategorien",
    )

    class Meta:
        verbose_name = "Anbieterprofil"
        verbose_name_plural = "Anbieterprofile"

    def __str__(self):
        return self.anzeigename

    @property
    def anzeigename(self):
        """Firmenname, falls vorhanden – sonst Vor- und Nachname – sonst E-Mail."""
        if self.firmenname:
            return self.firmenname
        voller_name = self.user.get_full_name()
        return voller_name or self.user.email

    def clean(self):
        """Regeln, die mehrere Felder betreffen."""
        super().clean()
        # user_id prüfen statt user: falls noch kein Benutzer gewählt ist, nicht abstürzen
        if self.user_id:
            if not self.user.ist_anbieter:
                raise ValidationError({"user": "Nur Anbieter können ein Anbieterprofil haben."})
            if self.user.ist_gewerblich and not self.firmenname:
                raise ValidationError({"firmenname": "Gewerbliche Anbieter müssen einen Firmennamen angeben."})


class Auftrag(Zeitstempel):
    """Eine Anfrage eines Kunden, z. B. 'Hecke schneiden in 10115 Berlin'."""

    class Status(models.TextChoices):
        OFFEN = "offen", "Offen"  # Anbieter können Angebote schicken
        VERGEBEN = "vergeben", "Vergeben"  # Kunde hat ein Angebot angenommen
        ERLEDIGT = "erledigt", "Erledigt"  # Arbeit ist fertig, Bewertung möglich
        GESCHLOSSEN = "geschlossen", "Geschlossen"  # vom Kunden ohne Vergabe beendet

    kunde = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="auftraege",  # Zugriff: kunde.auftraege.all()
        limit_choices_to={"rolle": User.Rolle.KUNDE},
        verbose_name="Kunde",
    )
    # PROTECT = Kategorie kann nicht gelöscht werden, solange Aufträge daran hängen
    kategorie = models.ForeignKey(
        Kategorie,
        on_delete=models.PROTECT,
        related_name="auftraege",
        verbose_name="Kategorie",
    )
    titel = models.CharField("Titel", max_length=150)
    beschreibung = models.TextField("Beschreibung")
    plz = models.CharField("PLZ", max_length=5, validators=[plz_validator])
    ort = models.CharField("Ort", max_length=100)
    # null=True: in der Datenbank darf das Feld leer sein; blank=True: im Formular optional
    wunschtermin = models.DateField("Wunschtermin", null=True, blank=True)
    # DecimalField statt FloatField: Geldbeträge müssen exakt sein (keine Rundungsfehler)
    budget = models.DecimalField(
        "Budget (€)",
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    status = models.CharField("Status", max_length=20, choices=Status.choices, default=Status.OFFEN)

    class Meta:
        verbose_name = "Auftrag"
        verbose_name_plural = "Aufträge"
        ordering = ["-erstellt_am"]  # neueste zuerst
        # Index = "Inhaltsverzeichnis" der Datenbank, macht häufige Suchen schneller.
        # Anbieter suchen später ständig nach offenen Aufträgen einer Kategorie.
        indexes = [models.Index(fields=["status", "kategorie"])]

    def __str__(self):
        return f"{self.titel} ({self.plz} {self.ort})"

    def clean(self):
        super().clean()
        if self.kunde_id and not self.kunde.ist_kunde:
            raise ValidationError({"kunde": "Nur Kunden können Aufträge erstellen."})


class Angebot(Zeitstempel):
    """Angebot eines Anbieters zu einem Auftrag."""

    class Status(models.TextChoices):
        OFFEN = "offen", "Offen"
        ANGENOMMEN = "angenommen", "Angenommen"
        ABGELEHNT = "abgelehnt", "Abgelehnt"
        ZURUECKGEZOGEN = "zurueckgezogen", "Zurückgezogen"

    auftrag = models.ForeignKey(
        Auftrag,
        on_delete=models.CASCADE,
        related_name="angebote",
        verbose_name="Auftrag",
    )
    anbieter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="abgegebene_angebote",
        limit_choices_to={"rolle__in": ANBIETER_ROLLEN},
        verbose_name="Anbieter",
    )
    preis = models.DecimalField(
        "Preis (€)",
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    nachricht = models.TextField("Nachricht an den Kunden")
    status = models.CharField("Status", max_length=20, choices=Status.choices, default=Status.OFFEN)

    class Meta:
        verbose_name = "Angebot"
        verbose_name_plural = "Angebote"
        ordering = ["-erstellt_am"]
        constraints = [
            # Jeder Anbieter darf pro Auftrag nur EIN Angebot abgeben
            models.UniqueConstraint(
                fields=["auftrag", "anbieter"],
                name="ein_angebot_pro_anbieter_und_auftrag",
                violation_error_message="Du hast für diesen Auftrag bereits ein Angebot abgegeben.",
            ),
            # Pro Auftrag darf höchstens EIN Angebot angenommen sein.
            # "condition" macht daraus einen Teil-Index: die Eindeutigkeit gilt nur
            # für Zeilen mit Status "angenommen".
            models.UniqueConstraint(
                fields=["auftrag"],
                condition=Q(status="angenommen"),
                name="max_ein_angenommenes_angebot_pro_auftrag",
                violation_error_message="Für diesen Auftrag wurde bereits ein Angebot angenommen.",
            ),
            # Preis darf nicht negativ sein – auch wenn jemand am Formular vorbei speichert
            models.CheckConstraint(condition=Q(preis__gte=0), name="angebot_preis_nicht_negativ"),
        ]

    def __str__(self):
        return f"{self.preis} € von {self.anbieter} für „{self.auftrag.titel}“"

    def clean(self):
        super().clean()
        if self.anbieter_id and not self.anbieter.ist_anbieter:
            raise ValidationError({"anbieter": "Nur Anbieter können Angebote abgeben."})


class Bewertung(models.Model):
    """Bewertung eines Anbieters durch den Kunden nach einem erledigten Auftrag."""

    # OneToOne: pro Auftrag genau eine Bewertung
    auftrag = models.OneToOneField(
        Auftrag,
        on_delete=models.CASCADE,
        related_name="bewertung",
        verbose_name="Auftrag",
    )
    # Kunde und Anbieter speichern wir zusätzlich direkt, damit z. B. der
    # Durchschnitt eines Anbieters mit einer einfachen Abfrage berechnet werden kann.
    kunde = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="abgegebene_bewertungen",
        verbose_name="Kunde",
    )
    anbieter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="erhaltene_bewertungen",
        verbose_name="Anbieter",
    )
    sterne = models.PositiveSmallIntegerField(
        "Sterne",
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    text = models.TextField("Kommentar", blank=True)
    erstellt_am = models.DateTimeField("Erstellt am", auto_now_add=True)

    class Meta:
        verbose_name = "Bewertung"
        verbose_name_plural = "Bewertungen"
        ordering = ["-erstellt_am"]
        constraints = [
            # Sterne nur von 1 bis 5 – zusätzlich zur Formularprüfung in der Datenbank erzwungen
            models.CheckConstraint(
                condition=Q(sterne__gte=1) & Q(sterne__lte=5),
                name="bewertung_sterne_1_bis_5",
                violation_error_message="Die Bewertung muss zwischen 1 und 5 Sternen liegen.",
            ),
        ]

    def __str__(self):
        return f"{self.sterne}★ für {self.anbieter} ({self.auftrag.titel})"

    def clean(self):
        super().clean()
        if self.auftrag_id and self.kunde_id and self.auftrag.kunde_id != self.kunde_id:
            raise ValidationError({"kunde": "Nur der Kunde des Auftrags darf bewerten."})
        if self.anbieter_id and not self.anbieter.ist_anbieter:
            raise ValidationError({"anbieter": "Bewertet werden können nur Anbieter."})
