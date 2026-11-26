"""
Zentrale Einstellungen des Projekts.

Geheime oder umgebungsabhängige Werte (SECRET_KEY, DEBUG, Datenbank ...) stehen
NICHT hier im Code, sondern in der Datei `.env`. Die wird mit `django-environ`
eingelesen und landet nie im Git-Repository.
"""

from pathlib import Path

import environ

# Projektordner (der Ordner, in dem manage.py liegt)
BASE_DIR = Path(__file__).resolve().parent.parent

# --- Umgebungsvariablen einlesen --------------------------------------------
# Hier legen wir Datentyp und Standardwert fest, falls ein Wert in der .env fehlt.
env = environ.Env(
    DEBUG=(bool, False),  # Sicherer Standard: Debug-Modus AUS
    ALLOWED_HOSTS=(list, []),
    CSRF_TRUSTED_ORIGINS=(list, []),
)
# .env-Datei lesen, falls vorhanden (im Docker-Container kommen die Werte
# später direkt als Umgebungsvariablen von Coolify, dann gibt es keine .env).
environ.Env.read_env(BASE_DIR / ".env")

# Geheimer Schlüssel für Signaturen (Sessions, Passwort-Reset-Links ...).
# Ohne Standardwert: Fehlt er, startet Django absichtlich nicht.
SECRET_KEY = env("SECRET_KEY")

# Debug-Modus zeigt ausführliche Fehlerseiten – NUR in der Entwicklung einschalten!
DEBUG = env("DEBUG")

# Hostnamen, unter denen die Seite erreichbar sein darf (Schutz vor gefälschten Host-Headern)
ALLOWED_HOSTS = env("ALLOWED_HOSTS")

# Herkunftsadressen, denen Formular-Absendungen über HTTPS vertraut werden (wichtig hinter Coolify)
CSRF_TRUSTED_ORIGINS = env("CSRF_TRUSTED_ORIGINS")


# --- Installierte Apps --------------------------------------------------------
INSTALLED_APPS = [
    # Mitgelieferte Django-Bausteine
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Unsere eigenen Apps
    "accounts",  # Benutzer und Anbieterprofile
    "marktplatz",  # Kategorien, Aufträge, Angebote, Bewertungen
]

# Middleware = Zwischenschichten, durch die jede Anfrage und Antwort läuft
# (z. B. Sicherheits-Header, Sessions, CSRF-Schutz, Login-Erkennung).
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",  # Sprache (Deutsch) aktivieren
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # Projektweiter Template-Ordner (Basis-Layout usw. kommt in Phase 2)
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# --- Datenbank ----------------------------------------------------------------
# Die Datenbank wird als URL angegeben, z. B.
#   Entwicklung:  sqlite:///db.sqlite3
#   Produktion:   postgres://benutzer:passwort@host:5432/datenbankname
# So wechseln wir später zu PostgreSQL, ohne den Code zu ändern.
DATABASES = {
    "default": env.db("DATABASE_URL", default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}"),
}


# --- Benutzer und Passwörter --------------------------------------------------
# Unser eigenes User-Modell (muss VOR der ersten Migration feststehen!)
AUTH_USER_MODEL = "accounts.User"

# Regeln für sichere Passwörter
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 10},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# --- Sprache und Zeit ---------------------------------------------------------
LANGUAGE_CODE = "de-de"
TIME_ZONE = "Europe/Berlin"
USE_I18N = True  # Übersetzungen aktiv (Admin erscheint auf Deutsch)
USE_TZ = True  # Zeiten intern in UTC speichern, in deutscher Zeit anzeigen


# --- Statische Dateien (CSS, JS, Bilder) ---------------------------------------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"  # Hierhin sammelt `collectstatic` für die Produktion

# Hochgeladene Dateien (z. B. Profilbilder, später)
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# Standard-Typ für automatisch angelegte Primärschlüssel (ID-Spalten)
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
