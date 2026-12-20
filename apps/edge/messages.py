from enum import StrEnum
from typing import Literal

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field
from pydantic import field_validator


class PhaseEnum(StrEnum):
    shredding = "shredding"
    heating = "heating"
    compression = "compression"
    cooling = "cooling"
    validating = "validating"


class Telemetry(BaseModel):
    model_config = ConfigDict(extra="ignore")
    seq: int = Field(ge=0)
    phase: PhaseEnum
    phase_elapsed_s: int = Field(ge=0)
    temp_c: float
    power_kw: float
    pressure_psi: float
    height_cm: float


class TelemetryMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")

    type: Literal["telemetry"] = "telemetry"
    payload: Telemetry


class MachineStatus(StrEnum):
    idle = "idle"
    running = "running"
    done = "done"
    fault = "fault"
    unknown = "unknown"  # edge-only: no fresh report from the ESP32


class Heartbeat(BaseModel):
    model_config = ConfigDict(extra="ignore")

    status: MachineStatus


class HeartbeatMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")

    type: Literal["heartbeat"] = "heartbeat"
    payload: Heartbeat


LDPE_RATIO = {30.0, 40.0, 50.0, 60.0, 70.0, 80.0}


class StartCommand(BaseModel):
    model_config = ConfigDict(extra="ignore")

    command_id: str
    type: Literal["start"] = "start"
    ldpe_pct: float

    @field_validator("ldpe_pct")
    @classmethod
    def validate_ldpe_pct(cls, v: float) -> float:
        if v not in LDPE_RATIO:
            raise ValueError(f"ldpe_pct must be one of {sorted(LDPE_RATIO)}")  # noqa: TRY003, EM102
        return v


class StopCommand(BaseModel):
    model_config = ConfigDict(extra="ignore")

    command_id: str
    type: Literal["stop"] = "stop"


class CommandAck(BaseModel):
    model_config = ConfigDict(extra="ignore")

    command_id: str
    success: bool
    message: str | None = None


class CommandAckMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")

    type: Literal["command_ack"] = "command_ack"
    payload: CommandAck
