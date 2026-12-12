from celery import shared_task
from django.db.models import F
from django.utils import timezone

from .models import MachineSession


@shared_task
def close_expired_machine_sessions():
    MachineSession.objects.filter(
        ended_at__isnull=True, expires_at__lte=timezone.now()
    ).update(ended_at=F("expires_at"))
