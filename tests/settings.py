"""Django settings for testing django-geoaddress."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv("SECRET_KEY", "test-secret-key-for-django-geoaddress")
DEBUG = True
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django_boosted.middleware.CurrentUserMiddleware",
]

ROOT_URLCONF = "tests.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": "db.sqlite3",
    }
}

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

ROOT_URLCONF = "tests.urls"
INSTALLED_APPS += [
    "django_boosted",
    "tests.app",
]

DJANGO_BOOSTED_VIEW_MODULES = ["tests.global_views"]

DJANGO_BOOSTED_ICONS = {
    "material": (
        '<span class="material-icons'
        '{% if class %} {{ class }}{% endif %}"'
        '{% if style %} style="{{ style }}"{% endif %}'
        '{% if title %} title="{{ title }}"{% endif %}'
        ' aria-hidden="true"{{ attrs }}>{{ icon }}</span>'
    ),
    "fa": (
        '<i class="fa-solid fa-{{ icon }}'
        '{% if class %} {{ class }}{% endif %}"'
        '{% if style %} style="{{ style }}"{% endif %}'
        '{% if title %} title="{{ title }}"{% endif %}'
        '{{ attrs }} aria-hidden="true"></i>'
    ),
}
