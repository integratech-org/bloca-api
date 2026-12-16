from io import BytesIO

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand
from PIL import Image
from PIL import ImageOps

NAMES = ["system_admin", "admin", "operator", "default"]


class Command(BaseCommand):
    help = "Upload default avatars per role"

    def handle(self, *args, **options):
        source = settings.BASE_DIR / "apps" / "users" / "assets"

        self.stdout.write(self.style.SUCCESS("■ Uploading default avatars..."))

        for role in NAMES:
            with Image.open(source / f"{role}.png") as original:
                img = ImageOps.fit(original, (512, 512), Image.Resampling.LANCZOS)

            buffer = BytesIO()
            img.save(buffer, format="WEBP", quality=85)

            name = f"avatars/defaults/{role}.webp"
            default_storage.delete(name)
            default_storage.save(name, ContentFile(buffer.getvalue()))

            self.stdout.write(f"■ Uploaded {name}")

        self.stdout.write(
            self.style.SUCCESS("■ Successfully uploaded default avatars.")
        )
