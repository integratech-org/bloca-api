from enum import StrEnum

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
            "avatar",
        ]
