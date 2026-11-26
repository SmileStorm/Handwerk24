"""Tests für die Marktplatz-Modelle und ihre Admin-Seiten."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Angebot, AnbieterProfil, Auftrag, Bewertung, Kategorie

User = get_user_model()


class TestDaten(TestCase):
    """
    Gemeinsame Testdaten für alle folgenden Testklassen.
    setUpTestData läuft nur EINMAL pro Klasse (schneller als setUp bei jedem Test).
    """

    @classmethod
    def setUpTestData(cls):
        cls.kunde = User.objects.create_user(email="kunde@beispiel.de", password="x")
        cls.anbieter = User.objects.create_user(
            email="anbieter@beispiel.de", password="x", rolle=User.Rolle.ANBIETER_PRIVAT
        )
        cls.firma = User.objects.create_user(
            email="firma@beispiel.de", password="x", rolle=User.Rolle.ANBIETER_GEWERBLICH
        )
        cls.garten = Kategorie.objects.create(name="Gartenarbeit", slug="gartenarbeit")
        cls.auftrag = Auftrag.objects.create(
            kunde=cls.kunde,
            kategorie=cls.garten,
            titel="Hecke schneiden",
            beschreibung="Ca. 20 m Thuja-Hecke",
            plz="01067",
            ort="Dresden",
        )


class KategorieTests(TestDaten):
    def test_str(self):
        self.assertEqual(str(self.garten), "Gartenarbeit")


class AnbieterProfilTests(TestDaten):
    def test_privater_anbieter_ohne_firmenname_ok(self):
        profil = AnbieterProfil(user=self.anbieter, plz="10115", ort="Berlin")
        profil.full_clean()  # full_clean = alle Prüfungen ausführen, wirft Fehler bei Problemen
        profil.save()
        profil.kategorien.add(self.garten)
        self.assertIn(self.garten, profil.kategorien.all())
        self.assertEqual(profil.umkreis_km, 25)  # Standardwert

    def test_gewerblicher_anbieter_braucht_firmenname(self):
        profil = AnbieterProfil(user=self.firma, plz="10115", ort="Berlin")
        with self.assertRaises(ValidationError) as fehler:
            profil.full_clean()
        self.assertIn("firmenname", fehler.exception.message_dict)

    def test_anzeigename_ist_firmenname(self):
        profil = AnbieterProfil(user=self.firma, firmenname="Grün GmbH", plz="10115", ort="Berlin")
        self.assertEqual(profil.anzeigename, "Grün GmbH")

    def test_kunde_darf_kein_anbieterprofil_haben(self):
        profil = AnbieterProfil(user=self.kunde, plz="10115", ort="Berlin")
        with self.assertRaises(ValidationError):
            profil.full_clean()

    def test_ungueltige_plz(self):
        for plz in ["1234", "123456", "ABCDE", "12 34"]:
            # subTest: bei einem Fehler wird angezeigt, WELCHE PLZ das Problem war
            with self.subTest(plz=plz):
                profil = AnbieterProfil(user=self.anbieter, plz=plz, ort="Berlin")
                with self.assertRaises(ValidationError):
                    profil.full_clean()


class AuftragTests(TestDaten):
    def test_neuer_auftrag_ist_offen(self):
        self.assertEqual(self.auftrag.status, Auftrag.Status.OFFEN)

    def test_plz_mit_fuehrender_null_bleibt_erhalten(self):
        self.auftrag.refresh_from_db()  # frisch aus der Datenbank laden
        self.assertEqual(self.auftrag.plz, "01067")

    def test_anbieter_darf_keinen_auftrag_erstellen(self):
        auftrag = Auftrag(
            kunde=self.anbieter, kategorie=self.garten, titel="x", beschreibung="x", plz="10115", ort="Berlin"
        )
        with self.assertRaises(ValidationError):
            auftrag.full_clean()

    def test_kategorie_mit_auftraegen_nicht_loeschbar(self):
        from django.db.models import ProtectedError

        with self.assertRaises(ProtectedError):
            self.garten.delete()


class AngebotTests(TestDaten):
    def test_angebot_anlegen(self):
        angebot = Angebot.objects.create(
            auftrag=self.auftrag, anbieter=self.anbieter, preis=Decimal("150.00"), nachricht="Mache ich gern."
        )
        self.assertEqual(angebot.status, Angebot.Status.OFFEN)
        self.assertEqual(self.auftrag.angebote.count(), 1)

    def test_nur_ein_angebot_pro_anbieter_und_auftrag(self):
        Angebot.objects.create(auftrag=self.auftrag, anbieter=self.anbieter, preis=100, nachricht="a")
        # transaction.atomic: der erwartete Datenbankfehler soll den Test nicht "kaputt" machen
        with self.assertRaises(IntegrityError), transaction.atomic():
            Angebot.objects.create(auftrag=self.auftrag, anbieter=self.anbieter, preis=90, nachricht="b")

    def test_nur_ein_angenommenes_angebot_pro_auftrag(self):
        Angebot.objects.create(
            auftrag=self.auftrag, anbieter=self.anbieter, preis=100, nachricht="a", status=Angebot.Status.ANGENOMMEN
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            Angebot.objects.create(
                auftrag=self.auftrag, anbieter=self.firma, preis=90, nachricht="b", status=Angebot.Status.ANGENOMMEN
            )

    def test_mehrere_abgelehnte_angebote_erlaubt(self):
        """Die Eindeutigkeit gilt nur für 'angenommen', nicht für andere Status."""
        for anbieter in (self.anbieter, self.firma):
            Angebot.objects.create(
                auftrag=self.auftrag, anbieter=anbieter, preis=100, nachricht="x", status=Angebot.Status.ABGELEHNT
            )
        self.assertEqual(self.auftrag.angebote.count(), 2)

    def test_negativer_preis_von_datenbank_abgelehnt(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Angebot.objects.create(auftrag=self.auftrag, anbieter=self.anbieter, preis=-5, nachricht="x")

    def test_kunde_darf_kein_angebot_abgeben(self):
        angebot = Angebot(auftrag=self.auftrag, anbieter=self.kunde, preis=100, nachricht="x")
        with self.assertRaises(ValidationError):
            angebot.full_clean()


class BewertungTests(TestDaten):
    def test_bewertung_anlegen(self):
        bewertung = Bewertung.objects.create(
            auftrag=self.auftrag, kunde=self.kunde, anbieter=self.anbieter, sterne=5, text="Top!"
        )
        self.assertEqual(self.anbieter.erhaltene_bewertungen.count(), 1)
        self.assertEqual(self.auftrag.bewertung, bewertung)

    def test_sterne_ausserhalb_1_bis_5_von_datenbank_abgelehnt(self):
        for sterne in (0, 6):
            with self.subTest(sterne=sterne):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    Bewertung.objects.create(
                        auftrag=self.auftrag, kunde=self.kunde, anbieter=self.anbieter, sterne=sterne
                    )

    def test_sterne_ausserhalb_1_bis_5_im_formular_abgelehnt(self):
        bewertung = Bewertung(auftrag=self.auftrag, kunde=self.kunde, anbieter=self.anbieter, sterne=6)
        with self.assertRaises(ValidationError):
            bewertung.full_clean()

    def test_nur_eine_bewertung_pro_auftrag(self):
        Bewertung.objects.create(auftrag=self.auftrag, kunde=self.kunde, anbieter=self.anbieter, sterne=4)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Bewertung.objects.create(auftrag=self.auftrag, kunde=self.kunde, anbieter=self.anbieter, sterne=2)

    def test_fremder_kunde_darf_nicht_bewerten(self):
        anderer = User.objects.create_user(email="anderer@beispiel.de", password="x")
        bewertung = Bewertung(auftrag=self.auftrag, kunde=anderer, anbieter=self.anbieter, sterne=3)
        with self.assertRaises(ValidationError):
            bewertung.full_clean()


class MarktplatzAdminTests(TestDaten):
    """Alle Admin-Seiten (Liste, Hinzufügen, Bearbeiten) müssen fehlerfrei laden."""

    def setUp(self):
        admin = User.objects.create_superuser(email="admin@beispiel.de", password="x")
        self.client.force_login(admin)

    def test_alle_admin_seiten_laden(self):
        profil = AnbieterProfil.objects.create(user=self.anbieter, plz="10115", ort="Berlin")
        angebot = Angebot.objects.create(auftrag=self.auftrag, anbieter=self.anbieter, preis=1, nachricht="x")
        bewertung = Bewertung.objects.create(
            auftrag=self.auftrag, kunde=self.kunde, anbieter=self.anbieter, sterne=5
        )
        objekte = {
            "kategorie": self.garten,
            "anbieterprofil": profil,
            "auftrag": self.auftrag,
            "angebot": angebot,
            "bewertung": bewertung,
        }
        for modell, objekt in objekte.items():
            for url in (
                reverse(f"admin:marktplatz_{modell}_changelist"),
                reverse(f"admin:marktplatz_{modell}_add"),
                reverse(f"admin:marktplatz_{modell}_change", args=[objekt.pk]),
            ):
                with self.subTest(url=url):
                    self.assertEqual(self.client.get(url).status_code, 200)
