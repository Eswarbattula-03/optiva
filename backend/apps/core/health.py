"""Lightweight health check endpoint verifying Django relational DB (+ optional MongoDB status)."""
from django.db import connection
from django.http import JsonResponse

from .mongodb import check_mongo_health


def healthz(request):
    mongo = check_mongo_health()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return JsonResponse(
            {
                "status": "ok",
                "database": "connected",
                "mongodb": {
                    "configured": mongo["configured"],
                    "connected": mongo["connected"],
                    "latency_ms": mongo["latency_ms"],
                },
            }
        )
    except Exception:
        return JsonResponse(
            {
                "status": "error",
                "database": "unavailable",
                "mongodb": {
                    "configured": mongo["configured"],
                    "connected": mongo["connected"],
                },
            },
            status=503,
        )
