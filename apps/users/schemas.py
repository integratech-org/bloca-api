from enum import StrEnum

from django.core.files.storage import default_storage
from ninja import ModelSchema
from ninja import Schema
from pydantic import EmailStr
from pydantic import Field
from pydantic import field_validator

from .models import User


class RoleEnum(StrEnum):
    SYSTEM_ADMIN = "system_admin"
    ADMIN = "admin"
    OPERATOR = "operator"


class GroupOut(Schema):
    id: int
    name: str


class MeOut(Schema):
    id: int
    username: str
    email: str
    role: RoleEnum | None
    phone_number: str | None
    avatar: str | None
    first_name: str
    last_name: str
    full_name: str
    address_line: str | None
    barangay: str | None
    city_municipality: str | None
    province: str | None
    is_superuser: bool
    is_staff: bool
    is_active: bool
    groups: list[GroupOut]
    user_permissions: list[str]

    @staticmethod
    def resolve_avatar(obj):
        if obj.avatar:
            return obj.avatar.url

        role = obj.role or "default"
        return default_storage.url(f"avatars/defaults/{role}.webp")

    @staticmethod
    def resolve_full_name(obj):
        return obj.get_full_name()

    @staticmethod
    def resolve_user_permissions(obj):
        return sorted(obj.get_all_permissions())


class MeUpdateIn(Schema):
    address_line: str = Field("", max_length=255, description="Address line")
    barangay: str = Field("", max_length=100, description="Barangay")
    city_municipality: str = Field(
        "", max_length=100, description="City or municipality"
    )
    province: str = Field("", max_length=100, description="Province")


class UserCreateIn(Schema):
    email: EmailStr = Field(min_length=1, max_length=254, description="Email address")
    first_name: str = Field(min_length=1, max_length=150, description="First name")
    last_name: str = Field(min_length=1, max_length=150, description="Last name")
    role: RoleEnum = Field(description="Role of the user")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.lower().strip() if isinstance(v, str) else v

    @field_validator("first_name", "last_name", mode="before")
    @classmethod
    def normalize_name(cls, v: str) -> str:
        return " ".join(word.capitalize() for word in v.split())


class UserCreateOut(ModelSchema):
    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name"]


class UserOut(ModelSchema):
    role: RoleEnum | None = None
    avatar: str

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "username",
            "first_name",
            "last_name",
            "is_active",
            "date_joined",
            "last_login",
        ]

    @staticmethod
    def resolve_avatar(obj):
        if obj.avatar:
            return obj.avatar.url

        role = obj.role or "default"
        return default_storage.url(f"avatars/defaults/{role}.webp")
