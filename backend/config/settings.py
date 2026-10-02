import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "local-development-only-hk-parking")
DEBUG = os.getenv("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(",")
INSTALLED_APPS = ["django.contrib.contenttypes", "parking"]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": os.getenv("MYSQL_DATABASE", "hk_parking"),
        "USER": os.getenv("MYSQL_USER", "parking"),
        "PASSWORD": os.getenv("MYSQL_PASSWORD", "parking_local_only"),
        "HOST": os.getenv("MYSQL_HOST", "127.0.0.1"),
        "PORT": os.getenv("MYSQL_PORT", "3308"),
        "OPTIONS": {
            "charset": "utf8mb4",
            "isolation_level": "read committed",
            "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
        },
        "TEST": {"NAME": "test_hk_parking"},
    }
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True
TIME_ZONE = "UTC"
LANGUAGE_CODE = "zh-hant"
APPEND_SLASH = False
CSRF_TRUSTED_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]
CSRF_COOKIE_SAMESITE = "Lax"
SECURE_CONTENT_TYPE_NOSNIFF = True
INITIAL_COIN_BALANCE = int(os.getenv("INITIAL_COIN_BALANCE", "10000"))
ADDITIONAL_CLAIM_COST = int(os.getenv("ADDITIONAL_CLAIM_COST", "1000"))
MAX_ACTIVE_CLAIMS = int(os.getenv("MAX_ACTIVE_CLAIMS", "5"))
STALE_AFTER_SECONDS = int(os.getenv("STALE_AFTER_SECONDS", "300"))
FREE_GRACE_SECONDS = int(os.getenv("FREE_GRACE_SECONDS", "600"))
COOKIE_MAX_AGE_HOURS = int(os.getenv("COOKIE_MAX_AGE_HOURS", "24"))
