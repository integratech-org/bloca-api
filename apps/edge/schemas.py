from datetime import datetime  # noqa: TC003

from ninja import Schema

from apps.batches.models import Batch  # noqa: TC001


class BatchResultIn(Schema):
    status: Batch.Status
    started_at: datetime
    ended_at: datetime
    ldpe_pct: float | None = None
    strength_mpa: float | None = None
    strength_model_version: str | None = None
    surface_ok: bool | None = None
    surface_score: float | None = None
    surface_model_version: str | None = None
