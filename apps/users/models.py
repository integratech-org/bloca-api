from django.contrib.auth.models import AbstractUser
from django.core.files.storage import default_storage
from django.db import models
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

    @property
    def avatar_url(self) -> str:
        if self.avatar:
            return self.avatar.url

        role_avatars = {
            "system_admin": "avatars/defaults/system-admin-blocky.svg",
            "admin": "avatars/defaults/admin-blocky.svg",
            "operator": "avatars/defaults/operator-blocky.svg",
        }

        avatar_path = role_avatars.get(
            self.role or "operator", role_avatars["operator"]
        )
        return default_storage.url(avatar_path)
