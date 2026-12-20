from datetime import datetime  # noqa: TC003
from enum import StrEnum
from uuid import UUID  # noqa: TC003

from ninja import ModelSchema
from ninja import Schema
from pydantic import Field
from pydantic import field_validator

from apps.edge.messages import LDPE_RATIO

from .models import Machine


class MachineOut(ModelSchema):
    deleted_at: datetime | None = Field(
        description="Timestamp when the machine was deleted, if applicable"
    )
    token_status: Machine.TokenStatus = Field(description="Status of the machine token")

    class Meta:
        model = Machine
        fields = ["id", "name", "site", "created_at", "updated_at", "deleted_at"]


class MachineCreateIn(Schema):
    name: str = Field(min_length=1, max_length=100, description="Name of the machine")
    site: str | None = Field(
        default=None, max_length=100, description="Site of the machine"
    )


class MachineCreateOut(ModelSchema):
    token: str = Field(description="Token for the machine")

    class Meta:
        model = Machine
        fields = [
            "name",
        ]


class MachineUpdateIn(Schema):
    name: str = Field(min_length=1, max_length=100, description="Name of the machine")
    site: str | None = Field(
        default=None, max_length=100, description="Site of the machine"
    )


class MachineUpdateOut(ModelSchema):
    class Meta:
        model = Machine
        fields = [
            "id",
            "name",
            "site",
        ]


class MachineIssueTokenOut(ModelSchema):
    token: str = Field(description="Token for the machine")

    class Meta:
        model = Machine
        fields = [
            "name",
        ]


class MachineSelectStatus(StrEnum):
    AVAILABLE = "available"
    OCCUPIED = "occupied"
    OFFLINE = "offline"


class MachineSelectOut(ModelSchema):
    status: MachineSelectStatus = Field(description="Current status of the machine")

    class Meta:
        model = Machine
        fields = [
            "id",
            "name",
            "site",
        ]


class MachineSessionOut(Schema):
    id: UUID = Field(description="ID of the machine session")
    machine_id: UUID = Field(
        description="ID of the machine associated with the session"
    )
    machine_name: str = Field(
        description="Name of the machine associated with the session"
    )
    started_at: datetime = Field(description="Timestamp when the session started")
    expires_at: datetime = Field(description="Timestamp when the session expires")

    @staticmethod
    def resolve_machine_name(obj):
        return obj.machine.name


class ClaimMachineSessionIn(Schema):
    machine_id: UUID = Field(description="ID of the machine to claim a session for")


class StartCommandIn(Schema):
    ldpe_pct: float

    @field_validator("ldpe_pct")
    @classmethod
    def validate_ldpe_pct(cls, v: float) -> float:
        if v not in LDPE_RATIO:
            raise ValueError(f"ldpe_pct must be one of {sorted(LDPE_RATIO)}")  # noqa: TRY003, EM102
        return v


class CommandOut(Schema):
    command_id: UUID
