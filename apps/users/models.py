from io import BytesIO

from django.contrib.auth.models import AbstractUser
from django.core.files.base import ContentFile
from django.db import models
from PIL import Image
from rolepermissions.roles import get_user_roles

from apps.common.models import BaseModel

from .managers import CustomUserManager


class User(BaseModel, AbstractUser):  # pyright: ignore[reportIncompatibleVariableOverride]
    email = models.EmailField(unique=True, null=False, blank=False)
    phone_number = models.CharField(max_length=15, blank=True)
    avatar = models.FileField(upload_to="avatars/", blank=True, null=True)

    address_line = models.CharField(max_length=255, blank=True)
    barangay = models.CharField(max_length=100, blank=True)
    city_municipality = models.CharField(max_length=100, blank=True)
    province = models.CharField(max_length=100, blank=True)

    objects = CustomUserManager()  # type: ignore[misc]

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username", "first_name", "last_name"]

    def __str__(self):
        return self.email

    @property
    def roles(self) -> list[str]:
        return [r.get_name() for r in get_user_roles(user=self)]  # pyright: ignore[reportOptionalMemberAccess]

    @property
    def role(self) -> str | None:
        roles = self.roles
        return roles[0] if roles else None

    def save(self, *args, **kwargs):
        is_new = not self.pk
        if is_new:
            super().save(*args, **kwargs)

        if self.avatar:
            try:
                old_instance = User.objects.get(pk=self.pk)
                old_avatar = old_instance.avatar if old_instance else None
            except User.DoesNotExist:
                old_avatar = None

            if old_avatar != self.avatar:
                self._process_avatar()

                if old_avatar:
                    old_avatar.delete(save=False)

        super().save(*args, **kwargs)

    def _process_avatar(self) -> None:
        if not self.avatar:
            return

        img = Image.open(self.avatar)

        if img.mode in ("RGBA", "LA", "P"):
            background = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "RGBA":
                background.paste(img, mask=img.split()[-1])
            else:
                background.paste(img)
            img = background  # type: ignore[assignment]

        max_size = (512, 512)
        img.thumbnail(max_size, Image.Resampling.LANCZOS)

        output = BytesIO()
        img.save(output, format="WEBP", quality=85, optimize=True)
        output.seek(0)

        # Rename to user_id.webp
        self.avatar.save(
            f"{self.id}.webp",
            ContentFile(output.read()),
            save=False,
        )
