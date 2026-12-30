"""Idempotent loader for OPTIVA's public catalog fixture (zero users, zero orders, zero PII)."""
from __future__ import annotations

import logging
import threading
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import BaseCommand

logger = logging.getLogger(__name__)
_seed_lock = threading.Lock()
_bootstrapped = False

FIXTURE_PATH = Path(__file__).resolve().parents[2] / "fixtures" / "optiva_catalog.json"


def ensure_public_catalog_loaded() -> bool:
    """
    Safely load OPTIVA's public catalog (SiteSetting, HeroBanner with official brand film,
    Categories, Products, studio ProductImages, Testimonials, Coupons) when empty.
    Never creates users, passwords, orders, payments, or PII.
    """
    global _bootstrapped
    if _bootstrapped:
        return False
    if not FIXTURE_PATH.is_file():
        return False

    from apps.core.models import HeroBanner
    from apps.products.models import Product

    # Fast path once populated (also prevents running during unit tests with custom fixtures)
    if HeroBanner.objects.exists() or Product.objects.exists():
        _bootstrapped = True
        return False

    with _seed_lock:
        if _bootstrapped:
            return False
        if HeroBanner.objects.exists() or Product.objects.exists():
            _bootstrapped = True
            return False
        try:
            call_command("loaddata", str(FIXTURE_PATH), verbosity=0)
            _bootstrapped = True
            logger.info("Loaded OPTIVA public catalog fixture (%s).", FIXTURE_PATH.name)
            return True
        except Exception as exc:
            logger.warning("Failed to auto-load OPTIVA catalog fixture: %s", type(exc).__name__)
            return False


class Command(BaseCommand):
    help = "Idempotently load OPTIVA public catalog fixture (brand film, products, categories, coupons)."

    def handle(self, *args, **options):
        loaded = ensure_public_catalog_loaded()
        if loaded:
            self.stdout.write(self.style.SUCCESS("Loaded OPTIVA public catalog fixture successfully."))
        else:
            self.stdout.write("OPTIVA public catalog already present (no changes made).")
