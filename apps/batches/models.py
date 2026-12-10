from django.db import models

from apps.common.models import BaseModel


def batch_upload_path(instance, filename):
    return f"batches/{instance.started_at:%Y-%m-%d}/{instance.pk}/{filename}"


class Batch(BaseModel):
    class Status(models.TextChoices):
        ENDED = "ended", "Ended"
        ABORTED = "aborted", "Aborted"

    batch_id = models.CharField(max_length=32, primary_key=True)
    machine = models.ForeignKey(
        "machines.Machine",
        on_delete=models.PROTECT,
        related_name="batches",
    )
    user = models.ForeignKey(
        "users.User",
        on_delete=models.PROTECT,
        related_name="batches",
        null=True,
        blank=True,
    )

    status = models.CharField(max_length=10, choices=Status.choices)
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField()
    ldpe_pct = models.FloatField(null=True, blank=True)

    strength_mpa = models.FloatField(null=True, blank=True)
    strength_model_version = models.CharField(max_length=50, blank=True)
    surface_ok = models.BooleanField(null=True, blank=True)
    surface_score = models.FloatField(null=True, blank=True)
    surface_model_version = models.CharField(max_length=50, blank=True)

    readings = models.FileField(
        upload_to=batch_upload_path,
        null=True,
        blank=True,
    )
    image = models.FileField(
        upload_to=batch_upload_path,
        null=True,
        blank=True,
    )

    def __str__(self):
        return self.batch_id
