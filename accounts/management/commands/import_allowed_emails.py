
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from accounts.models import AllowedEmail


class Command(BaseCommand):
    help = "Import allowed emails from a text file (one per line, or 'name,email')"

    def add_arguments(self, parser):
        parser.add_argument("file_path", help="Path to the emails text file")

    def handle(self, *args, **options):
        added = 0
        existing = 0
        invalid = []

        try:
            f = open(options["file_path"], encoding="utf-8-sig")
        except FileNotFoundError:
            raise CommandError("File not found: " + options["file_path"])

        with f:
            for line in f:
                line = line.strip()
                if not line:
                    continue

                parts = [p.strip() for p in line.split(",")]
                email = next((p for p in parts if "@" in p), "")
                name = next((p for p in parts if p and p != email), "")

                email = email.lower()

                try:
                    validate_email(email)
                except ValidationError:
                    invalid.append(line)
                    continue

                obj, created = AllowedEmail.objects.get_or_create(
                    email=email,
                    defaults={"name": name},
                )
                if created:
                    added += 1
                else:
                    existing += 1

        self.stdout.write(self.style.SUCCESS(f"Added: {added}"))
        self.stdout.write(f"Already in list: {existing}")
        if invalid:
            self.stdout.write(self.style.WARNING(f"Invalid lines skipped: {len(invalid)}"))
            for bad in invalid:
                self.stdout.write("  - " + bad)
