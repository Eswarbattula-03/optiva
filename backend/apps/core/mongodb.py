"""
OPTIVA MongoDB Atlas Utility (Synchronous PyMongo Driver).

IMPORTANT:
- Kept completely separate from Django's default relational database (SQLite/MySQL/PostgreSQL).
- Do NOT store Django auth users, password hashes, products, orders, or payments here.
- Intended for document workloads: AI assistant conversations, interaction history,
  user activity events, and analytics event documents.
- Credentials are read strictly from settings.MONGODB_URI (.env) — never hardcoded or logged.
"""
from __future__ import annotations

import logging
import threading
import time
from typing import Any

from django.conf import settings

logger = logging.getLogger(__name__)

# Standard collection names for future document features
COLL_AI_CONVERSATIONS = "ai_conversations"
COLL_AI_INTERACTIONS = "ai_interactions"
COLL_ACTIVITY_EVENTS = "user_activity_events"
COLL_ANALYTICS_EVENTS = "analytics_events"

_lock = threading.Lock()
_client = None
_client_uri = None
_last_init_error: str | None = None
_last_init_message: str | None = None


def is_mongodb_configured() -> bool:
    """Return True if MONGODB_URI is set to a non-placeholder connection string."""
    uri = getattr(settings, "MONGODB_URI", "") or ""
    if not uri:
        return False
    if "<username>" in uri or "<password>" in uri or "<cluster-host>" in uri:
        return False
    return uri.startswith(("mongodb://", "mongodb+srv://"))


def _get_tls_ca_file() -> str | None:
    try:
        import certifi

        return certifi.where()
    except ImportError:
        return None


def get_mongo_client():
    """
    Return a lazily initialized, thread-safe synchronous PyMongo MongoClient.
    Returns None if MONGODB_URI is not configured or PyMongo is unavailable.
    Never logs credentials or the raw URI.
    """
    global _client, _client_uri, _last_init_error, _last_init_message
    if not is_mongodb_configured():
        return None

    uri = settings.MONGODB_URI
    timeout_ms = int(getattr(settings, "MONGODB_TIMEOUT_MS", 5000))

    with _lock:
        if _client is not None and _client_uri == uri:
            return _client

        # Close previous client if URI changed at runtime
        if _client is not None:
            try:
                _client.close()
            except Exception:
                pass
            _client = None
        _last_init_error = None
        _last_init_message = None

        try:
            from pymongo import MongoClient
            from pymongo.errors import ConfigurationError
        except ImportError as exc:
            _last_init_error = type(exc).__name__
            _last_init_message = "PyMongo is not installed (run: pip install -r requirements.txt)."
            logger.warning("PyMongo is not installed; MongoDB integration disabled.")
            return None

        kwargs: dict[str, Any] = {
            "serverSelectionTimeoutMS": timeout_ms,
            "connectTimeoutMS": timeout_ms,
            "socketTimeoutMS": timeout_ms,
            "appname": "OPTIVA-Django-Backend",
            "retryWrites": True,
        }
        ca_file = _get_tls_ca_file()
        if ca_file and uri.startswith("mongodb+srv://"):
            kwargs["tlsCAFile"] = ca_file

        max_attempts = 2 if uri.startswith("mongodb+srv://") else 1
        for attempt in range(1, max_attempts + 1):
            try:
                _client = MongoClient(uri, **kwargs)
                _client_uri = uri
                _last_init_error = None
                _last_init_message = None
                return _client
            except ConfigurationError as exc:
                err_text = str(exc).lower()
                is_dns_timeout = "timed out" in err_text or "lifetime expired" in err_text
                if is_dns_timeout and attempt < max_attempts:
                    logger.warning(
                        "MongoDB SRV DNS lookup timed out on attempt %d/%d; retrying.",
                        attempt,
                        max_attempts,
                    )
                    continue
                _last_init_error = type(exc).__name__
                if is_dns_timeout or "dns" in err_text:
                    _last_init_message = (
                        "MongoDB DNS SRV/TXT lookup failed or timed out (ConfigurationError). "
                        "Check your network/DNS servers."
                    )
                else:
                    _last_init_message = (
                        "MongoDB URI or client configuration error (ConfigurationError). "
                        "Verify MONGODB_URI format and options in .env."
                    )
                logger.error("Failed to initialize MongoDB client: %s", type(exc).__name__)
                return None
            except Exception as exc:
                _last_init_error = type(exc).__name__
                _last_init_message = f"PyMongo client could not be initialized ({type(exc).__name__})."
                logger.error("Failed to initialize MongoDB client: %s", type(exc).__name__)
                return None
        return None


def get_mongo_db(db_name: str | None = None):
    """Return the configured MongoDB database handle, or None if unavailable."""
    client = get_mongo_client()
    if client is None:
        return None
    name = (db_name or getattr(settings, "MONGODB_DB_NAME", "optiva") or "optiva").strip()
    return client[name]


def get_collection(collection_name: str, db_name: str | None = None):
    """Return a PyMongo Collection handle, or None if MongoDB is unavailable."""
    db = get_mongo_db(db_name=db_name)
    if db is None:
        return None
    return db[collection_name]


def close_mongo_client() -> None:
    """Cleanly close the cached MongoClient (useful for tests or graceful shutdown)."""
    global _client, _client_uri, _last_init_error, _last_init_message
    with _lock:
        if _client is not None:
            try:
                _client.close()
            except Exception:
                pass
        _client = None
        _client_uri = None
        _last_init_error = None
        _last_init_message = None


def check_mongo_health() -> dict[str, Any]:
    """
    Ping MongoDB Atlas and return a sanitized health status dictionary.
    Never exposes connection strings, usernames, or passwords.
    """
    db_name = getattr(settings, "MONGODB_DB_NAME", "optiva") or "optiva"

    if not is_mongodb_configured():
        raw_uri = getattr(settings, "MONGODB_URI", "") or ""
        if raw_uri and any(p in raw_uri for p in ("<username>", "<password>", "<cluster-host>")):
            msg = "MONGODB_URI contains placeholder values. Replace with your real Atlas URI in .env."
        else:
            msg = "MONGODB_URI is not configured in .env."
        return {
            "configured": False,
            "connected": False,
            "database": db_name,
            "latency_ms": None,
            "message": msg,
        }

    client = get_mongo_client()
    if client is None:
        return {
            "configured": True,
            "connected": False,
            "database": db_name,
            "latency_ms": None,
            "message": _last_init_message
            or "PyMongo client could not be initialized.",
        }

    start = time.perf_counter()
    try:
        client.admin.command("ping")
        latency_ms = round((time.perf_counter() - start) * 1000, 1)
        return {
            "configured": True,
            "connected": True,
            "database": db_name,
            "latency_ms": latency_ms,
            "message": "MongoDB Atlas connection healthy.",
        }
    except Exception as exc:
        latency_ms = round((time.perf_counter() - start) * 1000, 1)
        return {
            "configured": True,
            "connected": False,
            "database": db_name,
            "latency_ms": latency_ms,
            "message": f"MongoDB ping failed ({type(exc).__name__}). Check Atlas IP allowlist, credentials, and network.",
        }
