from django.core.management.base import BaseCommand
from django.core.management.base import CommandError
from django.core.management.base import CommandParser
from django.db import transaction

from apps.batches.factories import BatchFactory


class Command(BaseCommand):
    help = "Seed the database with test batch data"

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--count", type=int, default=1, help="Number of batches to create"
        )

    def handle(self, *args, **options):
        count = options["count"]

        if count < 1:
            msg = "--count must be at least 1."
            raise CommandError(msg)

        self.stdout.write(self.style.SUCCESS(f"■ Seeding {count} batches..."))

        try:
            with transaction.atomic():
                BatchFactory.create_batch(count)
        except Exception as exc:
            msg = f"■ Failed to seed batches: {exc}"
            raise CommandError(msg) from exc

        self.stdout.write(self.style.SUCCESS(f"■ Successfully seeded {count} batches."))
