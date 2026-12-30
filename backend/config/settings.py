
"""
Django settings for OPTIVA TECHNOLOGIES.
Supports SQLite, PostgreSQL, local/Cloudinary/S3 media storage,
WhiteNoise, DRF, Razorpay and AI integrations.
"""

import os
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in (
        "1", "true", "yes", "on"
    )


def env_list(name: str, default: str = "") -> list[str]:
    raw = os.getenv(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


# ------------------------------------------------------------------------------
# Core Security Settings
# ------------------------------------------------------------------------------

_DEV_FALLBACK_SECRET = "optiva-dev-insecure-key-change-in-production-7f9e2c1a4b6d8e0f3a5c7e9b1d3f5a"
SECRET_KEY = os.getenv("SECRET_KEY", _DEV_FALLBACK_SECRET)

DEBUG = env_bool("DEBUG", True)

if not DEBUG and (not SECRET_KEY or SECRET_KEY == _DEV_FALLBACK_SECRET):
    from django.core.exceptions import ImproperlyConfigured

    raise ImproperlyConfigured(
        "SECRET_KEY environment variable must be set to a strong random value when DEBUG=False."
    )

# OPTIVA hosts & reverse-proxy configuration (env-driven — no hardcoded temporary URLs)
RENDER_EXTERNAL_HOSTNAME = os.getenv("RENDER_EXTERNAL_HOSTNAME", "").strip()
VERCEL_FRONTEND_URL = os.getenv("VERCEL_FRONTEND_URL", "").strip().rstrip("/")
ALLOW_VERCEL_ORIGINS = env_bool("ALLOW_VERCEL_ORIGINS", False)
CLOUDFLARE_TUNNEL_URL = os.getenv("CLOUDFLARE_TUNNEL_URL", "").strip().rstrip("/")
ALLOW_CLOUDFLARE_QUICK_TUNNEL = env_bool("ALLOW_CLOUDFLARE_QUICK_TUNNEL", False)

_default_hosts = "localhost,127.0.0.1,testserver" if DEBUG else ""
_allowed_hosts = env_list("ALLOWED_HOSTS", _default_hosts)
_default_csrf = "http://localhost:8000,http://127.0.0.1:8000" if DEBUG else ""
_csrf_origins = env_list("CSRF_TRUSTED_ORIGINS", _default_csrf)

if DEBUG:
    _allowed_hosts += ["localhost", "127.0.0.1", "testserver"]
    _csrf_origins += ["http://localhost:8000", "http://127.0.0.1:8000"]

if RENDER_EXTERNAL_HOSTNAME:
    _allowed_hosts.append(RENDER_EXTERNAL_HOSTNAME)
    _csrf_origins.append(f"https://{RENDER_EXTERNAL_HOSTNAME}")

if VERCEL_FRONTEND_URL:
    _parsed_vercel = urlparse(
        VERCEL_FRONTEND_URL if "://" in VERCEL_FRONTEND_URL else f"https://{VERCEL_FRONTEND_URL}"
    )
    if _parsed_vercel.hostname:
        _csrf_origins.append(f"{_parsed_vercel.scheme or 'https'}://{_parsed_vercel.hostname}")

if ALLOW_VERCEL_ORIGINS:
    _csrf_origins.append("https://*.vercel.app")

if CLOUDFLARE_TUNNEL_URL:
    _parsed_tunnel = urlparse(
        CLOUDFLARE_TUNNEL_URL if "://" in CLOUDFLARE_TUNNEL_URL else f"https://{CLOUDFLARE_TUNNEL_URL}"
    )
    if _parsed_tunnel.hostname:
        _allowed_hosts.append(_parsed_tunnel.hostname)
        _csrf_origins.append(f"{_parsed_tunnel.scheme or 'https'}://{_parsed_tunnel.hostname}")

# In local dev mode ONLY when explicitly enabled, allow ephemeral *.trycloudflare.com hosts
if DEBUG and ALLOW_CLOUDFLARE_QUICK_TUNNEL:
    _allowed_hosts.append(".trycloudflare.com")
    _csrf_origins.append("https://*.trycloudflare.com")

ALLOWED_HOSTS = list(dict.fromkeys(_allowed_hosts))
CSRF_TRUSTED_ORIGINS = list(dict.fromkeys(_csrf_origins))

# Recognize HTTPS forwarded by Render / Cloudflare / reverse proxies in all environments
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = env_bool("USE_X_FORWARDED_HOST", True)

_default_site_url = (
    f"https://{RENDER_EXTERNAL_HOSTNAME}"
    if RENDER_EXTERNAL_HOSTNAME
    else (CLOUDFLARE_TUNNEL_URL or "http://127.0.0.1:8000")
)
SITE_URL = os.getenv("SITE_URL", _default_site_url).rstrip("/")


# ------------------------------------------------------------------------------
# Application Definition
# ------------------------------------------------------------------------------

STORAGE_BACKEND = os.getenv(
    "STORAGE_BACKEND",
    "local"
).strip().lower()

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",

    "rest_framework",
    "rest_framework.authtoken",

    "apps.core",
    "apps.accounts",
    "apps.products",
    "apps.cart",
    "apps.orders",
    "apps.payments",
    "apps.assistant",
    "apps.analytics",
    "apps.media_studio",
    "apps.optiva_app",
]


if STORAGE_BACKEND == "cloudinary":
    try:
        import cloudinary
        import cloudinary_storage

        INSTALLED_APPS += [
            "cloudinary_storage",
            "cloudinary",
        ]
    except ImportError:
        STORAGE_BACKEND = "local"

elif STORAGE_BACKEND == "s3":
    try:
        import storages

        INSTALLED_APPS += ["storages"]
    except ImportError:
        STORAGE_BACKEND = "local"


MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.analytics.middleware.AnalyticsTrackingMiddleware",
]


ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.optiva_globals",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"


# ------------------------------------------------------------------------------
# Database (supports Managed MySQL, PostgreSQL, or local SQLite)
# ------------------------------------------------------------------------------

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "").strip()
POSTGRES_DB = os.getenv("POSTGRES_DB", "").strip()

if DATABASE_URL:
    parsed = urlparse(DATABASE_URL)

    engine_map = {
        "mysql": "django.db.backends.mysql",
        "mariadb": "django.db.backends.mysql",
        "postgres": "django.db.backends.postgresql",
        "postgresql": "django.db.backends.postgresql",
        "sqlite": "django.db.backends.sqlite3",
    }

    scheme = parsed.scheme.split("+")[0].lower()
    engine = engine_map.get(scheme, "django.db.backends.sqlite3")

    if engine == "django.db.backends.sqlite3":
        DATABASES = {
            "default": {
                "ENGINE": engine,
                "NAME": parsed.path or str(BASE_DIR / "db.sqlite3"),
            }
        }
    elif engine == "django.db.backends.mysql":
        mysql_options = {
            "charset": "utf8mb4",
            "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
        }
        if env_bool("MYSQL_SSL", True):
            mysql_options["ssl"] = {"ssl_mode": os.getenv("MYSQL_SSL_MODE", "REQUIRED")}
        DATABASES = {
            "default": {
                "ENGINE": engine,
                "NAME": parsed.path.lstrip("/"),
                "USER": parsed.username or "",
                "PASSWORD": parsed.password or "",
                "HOST": parsed.hostname or "localhost",
                "PORT": str(parsed.port or 3306),
                "CONN_MAX_AGE": 60,
                "OPTIONS": mysql_options,
            }
        }
    else:
        DATABASES = {
            "default": {
                "ENGINE": engine,
                "NAME": parsed.path.lstrip("/"),
                "USER": parsed.username or "",
                "PASSWORD": parsed.password or "",
                "HOST": parsed.hostname or "localhost",
                "PORT": str(parsed.port or 5432),
                "CONN_MAX_AGE": 60,
                "OPTIONS": {
                    "sslmode": os.getenv("POSTGRES_SSLMODE", "prefer")
                },
            }
        }

elif MYSQL_DATABASE:
    mysql_options = {
        "charset": "utf8mb4",
        "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
    }
    if env_bool("MYSQL_SSL", True):
        mysql_options["ssl"] = {"ssl_mode": os.getenv("MYSQL_SSL_MODE", "REQUIRED")}
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": MYSQL_DATABASE,
            "USER": os.getenv("MYSQL_USER", ""),
            "PASSWORD": os.getenv("MYSQL_PASSWORD", ""),
            "HOST": os.getenv("MYSQL_HOST", "localhost"),
            "PORT": os.getenv("MYSQL_PORT", "3306"),
            "CONN_MAX_AGE": 60,
            "OPTIONS": mysql_options,
        }
    }

elif POSTGRES_DB:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": POSTGRES_DB,
            "USER": os.getenv("POSTGRES_USER", "postgres"),
            "PASSWORD": os.getenv("POSTGRES_PASSWORD", ""),
            "HOST": os.getenv("POSTGRES_HOST", "localhost"),
            "PORT": os.getenv("POSTGRES_PORT", "5432"),
            "CONN_MAX_AGE": 60,
        }
    }

else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": os.getenv("SQLITE_PATH", str(BASE_DIR / "db.sqlite3")),
        }
    }


# ------------------------------------------------------------------------------
# Password Validation
# ------------------------------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"
    },
]

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.BCryptSHA256PasswordHasher",
]


# ------------------------------------------------------------------------------
# Internationalization
# ------------------------------------------------------------------------------

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"

USE_I18N = True
USE_TZ = True


# ------------------------------------------------------------------------------
# Static & Media Files
# ------------------------------------------------------------------------------

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = Path(os.getenv("MEDIA_ROOT", str(BASE_DIR / "media")))
SERVE_MEDIA_IN_PROD = env_bool("SERVE_MEDIA_IN_PROD", False)

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage"
    },
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        )
    },
}

if STORAGE_BACKEND == "cloudinary":
    CLOUDINARY_STORAGE = {
        "CLOUD_NAME": os.getenv("CLOUDINARY_CLOUD_NAME", ""),
        "API_KEY": os.getenv("CLOUDINARY_API_KEY", ""),
        "API_SECRET": os.getenv("CLOUDINARY_API_SECRET", ""),
    }

    STORAGES["default"] = {
        "BACKEND": "cloudinary_storage.storage.MediaCloudinaryStorage"
    }

elif STORAGE_BACKEND == "s3":
    AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID", "")
    AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY", "")
    AWS_STORAGE_BUCKET_NAME = os.getenv(
        "AWS_STORAGE_BUCKET_NAME",
        ""
    )
    AWS_S3_REGION_NAME = os.getenv(
        "AWS_S3_REGION_NAME",
        "ap-south-1"
    )
    AWS_S3_FILE_OVERWRITE = False
    AWS_DEFAULT_ACL = None
    AWS_QUERYSTRING_AUTH = False

    STORAGES["default"] = {
        "BACKEND": "storages.backends.s3boto3.S3Boto3Storage"
    }


DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# ------------------------------------------------------------------------------
# Authentication & Sessions
# ------------------------------------------------------------------------------

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "accounts:profile"
LOGOUT_REDIRECT_URL = "core:home"

SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = False

SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

SESSION_COOKIE_AGE = 60 * 60 * 24 * 14


# ------------------------------------------------------------------------------
# File Upload Limits
# ------------------------------------------------------------------------------

DATA_UPLOAD_MAX_MEMORY_SIZE = 50 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 50 * 1024 * 1024

OPTIVA_MAX_IMAGE_MB = 10
OPTIVA_MAX_VIDEO_MB = 100
OPTIVA_MAX_MODEL_MB = 50


# ------------------------------------------------------------------------------
# Email Configuration
# ------------------------------------------------------------------------------

EMAIL_BACKEND = os.getenv(
    "EMAIL_BACKEND",
    "django.core.mail.backends.console.EmailBackend",
)

EMAIL_HOST = os.getenv("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))

EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)

EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")

DEFAULT_FROM_EMAIL = os.getenv(
    "DEFAULT_FROM_EMAIL",
    "OPTIVA <noreply@optiva.tech>"
)


# ------------------------------------------------------------------------------
# Django REST Framework
# ------------------------------------------------------------------------------

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],

    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],

    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],

    "DEFAULT_THROTTLE_RATES": {
        "anon": "120/minute",
        "user": "300/minute",
        "assistant": "30/minute",
        "auth": "20/minute",
    },

    "DEFAULT_PAGINATION_CLASS":
        "rest_framework.pagination.PageNumberPagination",

    "PAGE_SIZE": 12,
}


# ------------------------------------------------------------------------------
# Payment Gateway & AI Assistant
# ------------------------------------------------------------------------------

RAZORPAY_KEY_ID = os.getenv(
    "RAZORPAY_KEY_ID",
    ""
).strip()

RAZORPAY_KEY_SECRET = os.getenv(
    "RAZORPAY_KEY_SECRET",
    ""
).strip()

RAZORPAY_WEBHOOK_SECRET = os.getenv(
    "RAZORPAY_WEBHOOK_SECRET",
    ""
).strip()

AI_PROVIDER = os.getenv(
    "AI_PROVIDER",
    "gemini"
).strip().lower()

GEMINI_API_KEY = os.getenv(
    "GEMINI_API_KEY",
    ""
).strip()

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-2.0-flash"
).strip()

OPENAI_API_KEY = os.getenv(
    "OPENAI_API_KEY",
    ""
).strip()

OPENAI_MODEL = os.getenv(
    "OPENAI_MODEL",
    "gpt-4o-mini"
).strip()

# ------------------------------------------------------------------------------
# MongoDB Atlas (separate document database — Django ORM remains unchanged)
# Used for future AI conversations, user activity, interaction history & analytics.
# ------------------------------------------------------------------------------
MONGODB_URI = os.getenv("MONGODB_URI", "").strip()
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "optiva").strip() or "optiva"
MONGODB_TIMEOUT_MS = int(os.getenv("MONGODB_TIMEOUT_MS", "5000"))
MONGODB_ASYNC_LOGGING = env_bool("MONGODB_ASYNC_LOGGING", True)


# ------------------------------------------------------------------------------
# Security Headers & Production Settings
# ------------------------------------------------------------------------------

X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

if not DEBUG:
    SECURE_SSL_REDIRECT = env_bool(
        "SECURE_SSL_REDIRECT",
        True
    )
    SECURE_REDIRECT_EXEMPT = [r"^healthz/$"]

    SESSION_COOKIE_SECURE = env_bool(
        "SESSION_COOKIE_SECURE",
        True
    )

    CSRF_COOKIE_SECURE = env_bool(
        "CSRF_COOKIE_SECURE",
        True
    )

    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True


# ------------------------------------------------------------------------------
# Cache
# ------------------------------------------------------------------------------

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "optiva-cache",
    }
}


# ------------------------------------------------------------------------------
# Logging
# ------------------------------------------------------------------------------

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,

    "formatters": {
        "simple": {
            "format": "[{levelname}] {asctime} {name}: {message}",
            "style": "{",
        },
    },

    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "simple",
        },
    },

    "root": {
        "handlers": ["console"],
        "level": "INFO" if not DEBUG else "WARNING",
    },
}
