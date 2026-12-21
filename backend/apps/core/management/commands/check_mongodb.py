"""Management command to safely check MongoDB Atlas connectivity via PyMongo."""
from django.core.management.base import BaseCommand

from apps.core.mongodb import check_mongo_health


class Command(BaseCommand):
    help = "Verify MongoDB Atlas connectivity without printing credentials."

    def handle(self, *args, **options):
        result = check_mongo_health()
        self.stdout.write(f"Configured : {result['configured']}")
        self.stdout.write(f"Connected  : {result['connected']}")
        self.stdout.write(f"Database   : {result['database']}")
        if result["latency_ms"] is not None:
            self.stdout.write(f"Latency    : {result['latency_ms']} ms")
        if result["connected"]:
            self.stdout.write(self.style.SUCCESS(result["message"]))
        else:
            self.stdout.write(self.style.WARNING(result["message"]))
