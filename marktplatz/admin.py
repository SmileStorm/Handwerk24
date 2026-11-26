"""Darstellung der Marktplatz-Modelle im Django-Admin (/admin/)."""

from django.contrib import admin

from .models import Angebot, AnbieterProfil, Auftrag, Bewertung, Kategorie


@admin.register(Kategorie)
class KategorieAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "aktiv")
    list_filter = ("aktiv",)
    search_fields = ("name",)
    # Slug beim Tippen des Namens automatisch vorschlagen ("Umzugshilfe" -> "umzugshilfe")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(AnbieterProfil)
class AnbieterProfilAdmin(admin.ModelAdmin):
    list_display = ("anzeigename", "user", "plz", "ort", "umkreis_km")
    list_filter = ("kategorien", "user__rolle")
    # Doppelter Unterstrich = Feld eines verknüpften Modells (hier: E-Mail des Users)
    search_fields = ("firmenname", "user__email", "plz", "ort")
    # Bequeme Auswahlbox mit zwei Spalten für die Kategorien
    filter_horizontal = ("kategorien",)
    # Suchfeld statt riesiger Dropdown-Liste, wenn es viele Benutzer gibt
    raw_id_fields = ("user",)


class AngebotInline(admin.TabularInline):
    """Zeigt die Angebote direkt auf der Bearbeiten-Seite eines Auftrags an."""

    model = Angebot
    extra = 0  # keine leeren Zusatzzeilen
    raw_id_fields = ("anbieter",)
    readonly_fields = ("erstellt_am",)


@admin.register(Auftrag)
class AuftragAdmin(admin.ModelAdmin):
    list_display = ("titel", "kategorie", "kunde", "plz", "ort", "status", "erstellt_am")
    list_filter = ("status", "kategorie")
    search_fields = ("titel", "beschreibung", "plz", "ort", "kunde__email")
    date_hierarchy = "erstellt_am"  # Zeitnavigation über der Liste
    raw_id_fields = ("kunde",)
    inlines = [AngebotInline]


@admin.register(Angebot)
class AngebotAdmin(admin.ModelAdmin):
    list_display = ("auftrag", "anbieter", "preis", "status", "erstellt_am")
    list_filter = ("status",)
    search_fields = ("auftrag__titel", "anbieter__email")
    raw_id_fields = ("auftrag", "anbieter")


@admin.register(Bewertung)
class BewertungAdmin(admin.ModelAdmin):
    list_display = ("auftrag", "anbieter", "kunde", "sterne", "erstellt_am")
    list_filter = ("sterne",)
    search_fields = ("auftrag__titel", "anbieter__email", "kunde__email", "text")
    raw_id_fields = ("auftrag", "kunde", "anbieter")
