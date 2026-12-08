from django.db import transaction
from ninja import UploadedFile  # noqa: TC002
from ninja.errors import HttpError

from apps.batches.models import Batch
from apps.machines.models import Machine  # noqa: TC001

from .schemas import BatchResultIn  # noqa: TC001


class EdgeService:
    @transaction.atomic
    def sync_batch(
        self,
        batch_id: str,
        machine: Machine,
        payload: BatchResultIn,
        readings: UploadedFile | None,
        image: UploadedFile | None,
    ) -> None:
        existing = Batch.objects.filter(pk=batch_id).first()
        if existing and existing.machine_id != machine.id:
            raise HttpError(409, "Batch ID already exists for another machine")

        batch, _ = Batch.objects.update_or_create(
            pk=batch_id, defaults={**payload.dict(), "machine": machine}
        )

        if readings:
            if batch.readings:
                batch.readings.delete(save=False)
            batch.readings.save("readings.csv.gz", readings, save=False)

        if image:
            if batch.image:
                batch.image.delete(save=False)
            batch.image.save("image.jpg", image, save=False)

        if readings or image:
            batch.save(update_fields=["readings", "image", "updated_at"])
