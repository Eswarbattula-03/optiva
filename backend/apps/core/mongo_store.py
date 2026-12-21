"""
Safe, non-blocking MongoDB document store operations for OPTIVA.

Collections (separate from Django ORM / SQLite):
- ai_conversations
- ai_interactions
- user_activity_events
- analytics_events

Safety guarantees:
- Strict collection allowlist (prevents arbitrary collection writes).
- Recursive metadata sanitization (blocks passwords, tokens, payment/PII fields).
- Automatic UTC timestamps (`created_at`, `updated_at`).
- Duplicate event prevention via unique sparse `event_key` / `session_id` upserts
  plus a lightweight in-process TTL guard for rapid duplicate page/activity events.
- Optional non-blocking background execution (`non_blocking=True`) so MongoDB
  latency or outages never slow down or break Django views/APIs.
- Never logs connection URIs, passwords, or sensitive credentials.
"""
from __future__ import annotations

import hashlib
import json
import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any

from django.conf import settings

from .mongodb import (
    COLL_ACTIVITY_EVENTS,
    COLL_AI_CONVERSATIONS,
    COLL_AI_INTERACTIONS,
    COLL_ANALYTICS_EVENTS,
    get_collection,
    get_mongo_db,
    is_mongodb_configured,
)

logger = logging.getLogger(__name__)

ALLOWED_COLLECTIONS = (
    COLL_AI_CONVERSATIONS,
    COLL_AI_INTERACTIONS,
    COLL_ACTIVITY_EVENTS,
    COLL_ANALYTICS_EVENTS,
)

# Keys containing any of these substrings (case-insensitive) are stripped from metadata
_SENSITIVE_KEY_SUBSTRINGS = (
    "password",
    "passwd",
    "pwd",
    "token",
    "secret",
    "authorization",
    "cookie",
    "signature",
    "card",
    "cvv",
    "cvc",
    "razorpay",
    "email",
    "phone",
    "mobile",
    "address",
    "postal",
    "zip",
    "api_key",
    "apikey",
    "session_key",
    "credit",
    "ssn",
)

# Bounded background thread pool for non-blocking application-level logging
_executor_lock = threading.Lock()
_executor: ThreadPoolExecutor | None = None

# Lightweight in-process TTL cache to suppress rapid duplicate noisy events
_dedupe_lock = threading.Lock()
_recent_events: dict[str, float] = {}
_DEDUPE_MAX_ENTRIES = 1024
_DEFAULT_DEDUPE_WINDOW_SEC = 2.0


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _validate_collection(name: str) -> None:
    if name not in ALLOWED_COLLECTIONS:
        raise ValueError(f"Unsupported MongoDB collection '{name}'. Allowed: {ALLOWED_COLLECTIONS}")


def _get_executor() -> ThreadPoolExecutor:
    global _executor
    with _executor_lock:
        if _executor is None:
            _executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="optiva-mongo")
        return _executor


def _submit_non_blocking(fn, *args, **kwargs) -> bool:
    """Submit a MongoDB write to the bounded daemon thread pool without raising."""
    try:
        _get_executor().submit(_safe_run, fn, *args, **kwargs)
        return True
    except Exception as exc:
        logger.warning("MongoDB background dispatch failed: %s", type(exc).__name__)
        return False


def _safe_run(fn, *args, **kwargs) -> None:
    try:
        fn(*args, **kwargs)
    except Exception as exc:
        logger.warning("MongoDB background write failed: %s", type(exc).__name__)


def _should_run_async(non_blocking: bool) -> bool:
    return bool(non_blocking and getattr(settings, "MONGODB_ASYNC_LOGGING", True))


def sanitize_metadata(data: Any, depth: int = 0) -> Any:
    """
    Recursively strip sensitive/PII keys and truncate overly long strings
    before persisting metadata to MongoDB.
    """
    if depth > 4:
        return None
    if isinstance(data, dict):
        cleaned: dict[str, Any] = {}
        for k, v in data.items():
            key_str = str(k)
            low = key_str.lower()
            if any(bad in low for bad in _SENSITIVE_KEY_SUBSTRINGS):
                continue
            cleaned[key_str[:64]] = sanitize_metadata(v, depth + 1)
        return cleaned
    if isinstance(data, (list, tuple)):
        return [sanitize_metadata(item, depth + 1) for item in list(data)[:25]]
    if isinstance(data, str):
        return data[:300]
    if isinstance(data, (int, float, bool)) or data is None:
        return data
    return str(data)[:120]


def _is_recent_duplicate(signature_parts: list[Any], window_sec: float = _DEFAULT_DEDUPE_WINDOW_SEC) -> bool:
    """Return True if an identical event signature was already seen inside window_sec."""
    if window_sec <= 0:
        return False
    try:
        raw = json.dumps(signature_parts, sort_keys=True, default=str)
    except TypeError:
        raw = "|".join(str(p) for p in signature_parts)
    key = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]
    now = time.monotonic()

    with _dedupe_lock:
        if len(_recent_events) >= _DEDUPE_MAX_ENTRIES:
            expired = [k for k, ts in _recent_events.items() if now - ts >= window_sec]
            for k in expired:
                _recent_events.pop(k, None)
            if len(_recent_events) >= _DEDUPE_MAX_ENTRIES:
                _recent_events.clear()
        prev = _recent_events.get(key)
        if prev is not None and (now - prev) < window_sec:
            return True
        _recent_events[key] = now
    return False


def clear_dedupe_cache() -> None:
    """Clear the in-process event deduplication cache (useful in tests)."""
    with _dedupe_lock:
        _recent_events.clear()


def ensure_mongo_indexes() -> dict[str, Any]:
    """
    Create/verify all 4 OPTIVA collections and their indexes idempotently.
    Returns sanitized summary dict; never raises on transient MongoDB failures.
    """
    db = get_mongo_db()
    if db is None:
        return {"ok": False, "collections": [], "message": "MongoDB unavailable or not configured."}

    try:
        from pymongo import ASCENDING, DESCENDING

        existing = set(db.list_collection_names())
        created: list[str] = []
        for coll_name in ALLOWED_COLLECTIONS:
            if coll_name not in existing:
                db.create_collection(coll_name)
                created.append(coll_name)

        # Indexes for ai_conversations
        db[COLL_AI_CONVERSATIONS].create_index(
            [("session_id", ASCENDING)], name="idx_ai_conv_session", unique=True, sparse=True
        )
        db[COLL_AI_CONVERSATIONS].create_index(
            [("user_id", ASCENDING), ("updated_at", DESCENDING)], name="idx_ai_conv_user_updated"
        )
        db[COLL_AI_CONVERSATIONS].create_index(
            [("created_at", DESCENDING)], name="idx_ai_conv_created"
        )

        # Indexes for ai_interactions
        db[COLL_AI_INTERACTIONS].create_index(
            [("conversation_id", ASCENDING), ("created_at", ASCENDING)], name="idx_ai_int_conv_time"
        )
        db[COLL_AI_INTERACTIONS].create_index(
            [("user_id", ASCENDING), ("created_at", DESCENDING)], name="idx_ai_int_user_time"
        )
        db[COLL_AI_INTERACTIONS].create_index(
            [("provider", ASCENDING)], name="idx_ai_int_provider"
        )
        db[COLL_AI_INTERACTIONS].create_index(
            [("event_key", ASCENDING)], name="idx_ai_int_event_key", unique=True, sparse=True
        )

        # Indexes for user_activity_events
        db[COLL_ACTIVITY_EVENTS].create_index(
            [("event_type", ASCENDING), ("created_at", DESCENDING)], name="idx_act_type_time"
        )
        db[COLL_ACTIVITY_EVENTS].create_index(
            [("user_id", ASCENDING), ("created_at", DESCENDING)], name="idx_act_user_time"
        )
        db[COLL_ACTIVITY_EVENTS].create_index(
            [("created_at", DESCENDING)], name="idx_act_created"
        )
        db[COLL_ACTIVITY_EVENTS].create_index(
            [("event_key", ASCENDING)], name="idx_act_event_key", unique=True, sparse=True
        )

        # Indexes for analytics_events
        db[COLL_ANALYTICS_EVENTS].create_index(
            [("event_type", ASCENDING), ("created_at", DESCENDING)], name="idx_an_type_time"
        )
        db[COLL_ANALYTICS_EVENTS].create_index(
            [("path", ASCENDING), ("created_at", DESCENDING)], name="idx_an_path_time"
        )
        db[COLL_ANALYTICS_EVENTS].create_index(
            [("created_at", DESCENDING)], name="idx_an_created"
        )
        db[COLL_ANALYTICS_EVENTS].create_index(
            [("event_key", ASCENDING)], name="idx_an_event_key", unique=True, sparse=True
        )

        summary = {
            name: sorted(db[name].index_information().keys()) for name in ALLOWED_COLLECTIONS
        }
        return {
            "ok": True,
            "created": created,
            "collections": list(ALLOWED_COLLECTIONS),
            "indexes": summary,
        }
    except Exception as exc:
        logger.warning("Failed to ensure MongoDB indexes: %s", type(exc).__name__)
        return {"ok": False, "collections": [], "message": f"Index setup failed ({type(exc).__name__})."}


def insert_document(
    collection_name: str,
    data: dict[str, Any],
    dedupe_key: str | None = None,
) -> str | None:
    """
    Safely insert a document with automatic UTC timestamps.
    When dedupe_key is provided, performs an idempotent upsert on `event_key`
    to prevent duplicate documents even across workers or retries.
    Returns inserted/existing ID str or None.
    """
    _validate_collection(collection_name)
    coll = get_collection(collection_name)
    if coll is None:
        return None
    now = _utc_now()
    doc = dict(data)
    doc.setdefault("created_at", now)
    doc["updated_at"] = now
    try:
        if dedupe_key:
            event_key = str(dedupe_key)[:160]
            doc["event_key"] = event_key
            res = coll.update_one(
                {"event_key": event_key},
                {"$setOnInsert": doc},
                upsert=True,
            )
            if getattr(res, "upserted_id", None) is not None:
                return str(res.upserted_id)
            existing = coll.find_one({"event_key": event_key})
            return str(existing["_id"]) if existing and "_id" in existing else None
        res = coll.insert_one(doc)
        return str(res.inserted_id)
    except Exception as exc:
        logger.warning("MongoDB insert failed on %s: %s", collection_name, type(exc).__name__)
        return None


def _upsert_ai_conversation(
    session_id: str,
    user_id: int | None,
    title: str,
    metadata: dict[str, Any],
) -> str | None:
    coll = get_collection(COLL_AI_CONVERSATIONS)
    if coll is None:
        return None
    now = _utc_now()
    set_fields: dict[str, Any] = {
        "title": title[:160],
        "metadata": metadata,
        "updated_at": now,
    }
    if user_id is not None:
        set_fields["user_id"] = user_id
    set_on_insert: dict[str, Any] = {
        "session_id": session_id,
        "created_at": now,
    }
    if user_id is None:
        set_on_insert["user_id"] = None
    try:
        res = coll.update_one(
            {"session_id": session_id},
            {"$set": set_fields, "$setOnInsert": set_on_insert},
            upsert=True,
        )
        if getattr(res, "upserted_id", None) is not None:
            return str(res.upserted_id)
        existing = coll.find_one({"session_id": session_id})
        return str(existing["_id"]) if existing and "_id" in existing else None
    except Exception as exc:
        logger.warning("MongoDB upsert failed on %s: %s", COLL_AI_CONVERSATIONS, type(exc).__name__)
        return None


def find_one_document(collection_name: str, query: dict[str, Any]) -> dict[str, Any] | None:
    """Safely retrieve a single document matching query, or None."""
    _validate_collection(collection_name)
    coll = get_collection(collection_name)
    if coll is None:
        return None
    try:
        return coll.find_one(query)
    except Exception as exc:
        logger.warning("MongoDB find_one failed on %s: %s", collection_name, type(exc).__name__)
        return None


def find_documents(
    collection_name: str,
    query: dict[str, Any] | None = None,
    limit: int = 20,
    sort_field: str = "created_at",
    descending: bool = True,
) -> list[dict[str, Any]]:
    """Safely retrieve a bounded list of documents matching query."""
    _validate_collection(collection_name)
    coll = get_collection(collection_name)
    if coll is None:
        return []
    try:
        direction = -1 if descending else 1
        cursor = coll.find(query or {}).sort(sort_field, direction).limit(max(1, min(limit, 100)))
        return list(cursor)
    except Exception as exc:
        logger.warning("MongoDB find failed on %s: %s", collection_name, type(exc).__name__)
        return []


def update_document(
    collection_name: str,
    query: dict[str, Any],
    updates: dict[str, Any],
) -> int:
    """Safely update matching document fields and refresh updated_at. Returns modified count."""
    _validate_collection(collection_name)
    coll = get_collection(collection_name)
    if coll is None:
        return 0
    payload = dict(updates)
    payload["updated_at"] = _utc_now()
    try:
        res = coll.update_one(query, {"$set": payload})
        return int(res.modified_count)
    except Exception as exc:
        logger.warning("MongoDB update failed on %s: %s", collection_name, type(exc).__name__)
        return 0


def delete_document(collection_name: str, query: dict[str, Any]) -> int:
    """Safely delete a single document matching query. Returns deleted count."""
    _validate_collection(collection_name)
    coll = get_collection(collection_name)
    if coll is None:
        return 0
    try:
        res = coll.delete_one(query)
        return int(res.deleted_count)
    except Exception as exc:
        logger.warning("MongoDB delete failed on %s: %s", collection_name, type(exc).__name__)
        return 0


# ---------------------------------------------------------------------------
# Application-level OPTIVA logging helpers (safe, sanitized, deduplicated)
# ---------------------------------------------------------------------------

def log_ai_conversation(
    session_id: str,
    user_id: int | None,
    title: str,
    metadata: dict | None = None,
    non_blocking: bool = False,
) -> str | None:
    """Upsert an AI conversation keyed by session_id (prevents duplicate records)."""
    safe_session = str(session_id).strip()[:120]
    if not safe_session:
        return None
    safe_title = str(title or "OPTIVA AI Session")[:160]
    safe_meta = sanitize_metadata(metadata or {})
    if _should_run_async(non_blocking):
        if not is_mongodb_configured():
            return None
        ok = _submit_non_blocking(_upsert_ai_conversation, safe_session, user_id, safe_title, safe_meta)
        return "queued" if ok else None
    return _upsert_ai_conversation(safe_session, user_id, safe_title, safe_meta)


def log_ai_interaction(
    conversation_id: str,
    user_id: int | None,
    role: str,
    content: str,
    provider: str = "optiva-fallback",
    dedupe_key: str | None = None,
    non_blocking: bool = False,
) -> str | None:
    """Record a single AI message turn with optional idempotent dedupe_key."""
    safe_role = role if role in ("user", "assistant") else "user"
    safe_content = str(content or "")[:4000]
    doc = {
        "conversation_id": str(conversation_id)[:120],
        "user_id": user_id,
        "role": safe_role,
        "content": safe_content,
        "provider": str(provider or "optiva-fallback")[:64],
    }
    if _should_run_async(non_blocking):
        if not is_mongodb_configured():
            return None
        ok = _submit_non_blocking(insert_document, COLL_AI_INTERACTIONS, doc, dedupe_key)
        return "queued" if ok else None
    return insert_document(COLL_AI_INTERACTIONS, doc, dedupe_key=dedupe_key)


def log_user_activity(
    event_type: str,
    user_id: int | None,
    metadata: dict | None = None,
    dedupe_key: str | None = None,
    dedupe_window_sec: float = _DEFAULT_DEDUPE_WINDOW_SEC,
    non_blocking: bool = False,
) -> str | None:
    """Record a sanitized user activity event without PII, tokens, or secrets."""
    safe_type = str(event_type or "").strip()[:64]
    if not safe_type:
        return None
    safe_meta = sanitize_metadata(metadata or {})
    if not dedupe_key and _is_recent_duplicate(["act", safe_type, user_id, safe_meta], dedupe_window_sec):
        return None
    doc = {"event_type": safe_type, "user_id": user_id, "metadata": safe_meta}
    if _should_run_async(non_blocking):
        if not is_mongodb_configured():
            return None
        ok = _submit_non_blocking(insert_document, COLL_ACTIVITY_EVENTS, doc, dedupe_key)
        return "queued" if ok else None
    return insert_document(COLL_ACTIVITY_EVENTS, doc, dedupe_key=dedupe_key)


def log_analytics_event(
    event_type: str,
    path: str,
    user_id: int | None = None,
    metadata: dict | None = None,
    dedupe_key: str | None = None,
    dedupe_window_sec: float = _DEFAULT_DEDUPE_WINDOW_SEC,
    non_blocking: bool = False,
) -> str | None:
    """Record a sanitized analytics event without PII, tokens, or secrets."""
    safe_type = str(event_type or "").strip()[:64]
    if not safe_type:
        return None
    safe_path = str(path or "/")[:255]
    safe_meta = sanitize_metadata(metadata or {})
    if not dedupe_key and _is_recent_duplicate(["an", safe_type, safe_path, user_id, safe_meta], dedupe_window_sec):
        return None
    doc = {"event_type": safe_type, "path": safe_path, "user_id": user_id, "metadata": safe_meta}
    if _should_run_async(non_blocking):
        if not is_mongodb_configured():
            return None
        ok = _submit_non_blocking(insert_document, COLL_ANALYTICS_EVENTS, doc, dedupe_key)
        return "queued" if ok else None
    return insert_document(COLL_ANALYTICS_EVENTS, doc, dedupe_key=dedupe_key)
