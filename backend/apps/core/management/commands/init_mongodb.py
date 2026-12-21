"""Management command to create/verify OPTIVA MongoDB Atlas collections and indexes."""
from django.core.management.base import BaseCommand

from apps.core.mongo_store import ensure_mongo_indexes


class Command(BaseCommand):
    help = "Create or verify OPTIVA MongoDB collections and indexes safely."

    def handle(self, *args, **options):
        result = ensure_mongo_indexes()
        if not result.get("ok"):
            self.stdout.write(self.style.WARNING(result.get("message", "Unable to initialize MongoDB.")))
            return
        self.stdout.write(self.style.SUCCESS("MongoDB collections and indexes verified."))
        if result.get("created"):
            self.stdout.write(f"Newly created collections: {', '.join(result['created'])}")
        for name, idxs in result.get("indexes", {}).items():
            self.stdout.write(f"  - {name}: {', '.join(idxs)}")
