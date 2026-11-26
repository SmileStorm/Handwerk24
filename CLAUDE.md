# CLAUDE.md – Projektleitfaden

Diese Datei liest Claude zu Beginn jeder Sitzung. Sie hält fest, **was** wir bauen,
**womit** und **nach welchen Regeln** gearbeitet wird.

## Projektbeschreibung

Online-Marktplatz für Dienstleistungen in Deutschland (Vorbild: Thumbtack).

- **Kunden** stellen Aufträge ein (z. B. Gartenarbeit, Umzugshilfe).
- **Anbieter** aus der Region (PLZ-basierter Umkreis) sehen passende offene Aufträge
  in ihren Kategorien und schicken Angebote.
- Der Kunde **nimmt ein Angebot an**, danach können Kunde und Anbieter **chatten**.
- Nach erledigtem Auftrag **bewertet** der Kunde den Anbieter; der Durchschnitt
  erscheint im Anbieterprofil.

Der Entwickler ist Azubi Fachinformatiker Systemintegration und programmiert hobbymäßig
in Python. Das Projekt dient vor allem dem Lernen, soll aber so sauber sein, dass es
später produktiv laufen kann.

## Technik

- **Backend:** Python 3.13 + **Django 5.2 LTS** (Langzeit-Support bis April 2028)
- **User-Modell:** eigenes User-Modell (`accounts.User`, `AUTH_USER_MODEL`)
  - Login mit **E-Mail + Passwort**, kein Benutzername; **optionale 2FA** (TOTP-App) ab Phase 2
  - Genau **eine Rolle** pro Konto: `kunde`, `anbieter_privat`, `anbieter_gewerblich`
    (gewerbliche Anbieter brauchen einen Firmennamen)
- **Frontend:** Django-Templates + HTMX, Styling mit **Pico.css** (kein Build-Schritt), **mobil-first**
- **Datenbank:** Entwicklung mit SQLite, später PostgreSQL
- **Server:** netcup-VPS mit Coolify
  - Coolify belegt Port 8000 → **Dev-Server immer auf Port 8100 und nur an 127.0.0.1 binden**:
    `python manage.py runserver 127.0.0.1:8100`
- **Deployment (später):** Docker-Container über Coolify
- **Secrets:** ausschließlich in `.env` (steht in `.gitignore`, wird nie committet).
  Eine `.env.example` ohne echte Werte dient als Vorlage.

## Projektstruktur und Befehle

```
config/      Einstellungen, URLs
accounts/    User-Modell, Validatoren (z. B. PLZ)
marktplatz/  Kategorie, AnbieterProfil, Auftrag, Angebot, Bewertung
```
Abhängigkeiten zeigen nur in eine Richtung: `marktplatz → accounts` (nie umgekehrt).

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # danach SECRET_KEY eintragen
python manage.py migrate
python manage.py test
python manage.py runserver 127.0.0.1:8100
```

Wichtige Regeln stehen zusätzlich als Datenbank-Constraints im Modell
(ein Angebot pro Anbieter und Auftrag, max. ein angenommenes Angebot, Sterne 1–5).

## Arbeitsregeln

1. **Jeder Code wird verständlich auf Deutsch kommentiert.**
   (Bezeichner von Django/Python bleiben natürlich wie sie sind.)
2. **Fachbegriffe kurz erklären**, wenn sie das erste Mal vorkommen.
3. **In kleinen Phasen arbeiten.** Nach jeder Phase kurz zusammenfassen:
   was wurde gemacht und warum.
4. **Zu jeder Phase einfache Tests schreiben** (Django-Testframework, `python manage.py test`).
5. **Bei Unklarheiten nachfragen statt raten.**
6. Vor dem Start einer Phase den Plan zeigen und auf Freigabe warten.

## Phasen

1. Projekt-Setup (venv, Django, Git, `.gitignore`, `.env`) und Datenmodell:
   User, Kategorie, AnbieterProfil, Auftrag, Angebot, Bewertung – alles im Admin registriert
2. Registrierung, Login, Logout, Profilseiten – getrennt nach Kunde und Anbieter
3. Kunden erstellen, bearbeiten und schließen Aufträge
4. Anbieter sehen offene Aufträge in ihren Kategorien und ihrem Umkreis (PLZ-basiert)
   und schicken Angebote
5. Kunde nimmt Angebot an, danach einfacher Chat zwischen beiden
6. Bewertungen nach erledigtem Auftrag, Durchschnitt im Anbieterprofil
7. Docker-Setup und Deployment über Coolify mit PostgreSQL
8. (später) Bezahlung über Stripe Connect

## Projektstand

<!-- Nach jeder abgeschlossenen Phase hier kurz ergänzen. -->
- **Phase 1 abgeschlossen** (Setup, Datenmodell, Admin, 35 Tests).
