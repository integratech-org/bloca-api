from ninja import ModelSchema

from .models import Batch


class BatchOut(ModelSchema):
    class Meta:
        model = Batch
        fields = [
            "batch_id",
            "machine",
            "status",
            "started_at",
            "ended_at",
            "ldpe_pct",
            "strength_mpa",
            "surface_ok",
            "created_at",
            "updated_at",
        ]
