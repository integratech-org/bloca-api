import asyncio
import json
import secrets
import uuid
from collections.abc import AsyncGenerator  # noqa: TC003
from typing import Literal
from uuid import UUID

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings
from django.core.cache import cache
from django.db import IntegrityError
from django.db import transaction
from django.db.models import F
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from ninja.errors import HttpError

from apps.common.utils import hash_token
from apps.edge.messages import MachineStatus
from apps.edge.messages import StartCommand
from apps.edge.messages import StopCommand
from apps.machines.filters import MachineFilterSchema  # noqa: TC001
from apps.users.models import User  # noqa: TC001

from .models import Machine
from .models import MachineSession
from .schemas import MachineCreateIn
from .schemas import MachineSelectStatus
from .schemas import MachineUpdateIn


class MachineService:
    def list_machines(self, filters: MachineFilterSchema | None):
        machines = Machine.objects.all_with_deleted()
        if filters:
            return filters.filter(machines)
        return machines.filter(deleted_at__isnull=True)

    def list_selectable_machines(self, operator: User):
        machines = list(
            Machine.objects.filter(
                revoked_at__isnull=True,
                token_hash__isnull=False,
            )
            .only("id", "name", "site")
            .order_by("name")
        )

        occupied_ids = set(
            MachineSession.objects.filter(
                ended_at__isnull=True, expires_at__gt=timezone.now()
            )
            .exclude(operator=operator)
            .values_list("machine_id", flat=True)
        )

        keys = {m.id: f"machine:{m.id}:heartbeat" for m in machines}
        heartbeats = cache.get_many(keys.values())

        for m in machines:
            hb = heartbeats.get(keys[m.id])
            if hb is None or hb.get("status") == MachineStatus.unknown:
                m.status = MachineSelectStatus.OFFLINE
            elif m.id in occupied_ids:
                m.status = MachineSelectStatus.OCCUPIED
            else:
                m.status = MachineSelectStatus.AVAILABLE

        return machines

    def get_current_session(self, operator: User) -> MachineSession | None:
        return (
            MachineSession.objects.select_related("machine")
            .filter(
                operator=operator, ended_at__isnull=True, expires_at__gt=timezone.now()
            )
            .first()
        )

    def claim_machine_session(self, operator: User, machine_id: UUID) -> MachineSession:
        machine = Machine.objects.filter(
            revoked_at__isnull=True,
            token_hash__isnull=False,
            pk=machine_id,
        ).first()
        if not machine:
            raise HttpError(404, "Machine not found or token revoked.")

        try:
            with transaction.atomic():
                MachineSession.objects.filter(
                    Q(machine=machine) | Q(operator=operator),
                    ended_at__isnull=True,
                    expires_at__lte=timezone.now(),
                ).update(ended_at=F("expires_at"))

                current = (
                    MachineSession.objects.select_for_update()
                    .filter(operator=operator, ended_at__isnull=True)
                    .first()
                )

                if current:
                    if current.machine_id == machine_id:  # pyright: ignore[reportAttributeAccessIssue]
                        current.expires_at = (
                            timezone.now() + settings.MACHINE_SESSION_TTL
                        )
                        current.save(update_fields=["expires_at"])
                        return current

                    current.ended_at = timezone.now()
                    current.save(update_fields=["ended_at"])

                return MachineSession.objects.create(
                    machine=machine,
                    operator=operator,
                    expires_at=timezone.now() + settings.MACHINE_SESSION_TTL,
                )
        except IntegrityError:
            raise HttpError(409, "Machine is already occupied.") from None

    def end_machine_session(self, operator) -> None:
        MachineSession.objects.filter(operator=operator, ended_at__isnull=True).update(
            ended_at=timezone.now()
        )

    @transaction.atomic
    def create_machine(self, payload: MachineCreateIn) -> Machine:
        token = secrets.token_urlsafe(32)
        machine = Machine.objects.create(
            **payload.dict(),
            token_hash=hash_token(token),
        )
        machine.token = token  # type: ignore[attr-defined]  # pyright: ignore[reportAttributeAccessIssue]
        return machine

    def force_end_machine_session(self, machine_id: UUID):
        return MachineSession.objects.filter(
            machine_id=machine_id, ended_at__isnull=True
        ).update(ended_at=timezone.now())

    def get_machine(self, machine_id: UUID) -> Machine:
        return get_object_or_404(Machine, id=machine_id)

    def update_machine(self, machine_id: UUID, payload: MachineUpdateIn) -> Machine:
        machine = get_object_or_404(Machine, id=machine_id)
        for attr, value in payload.dict().items():
            setattr(machine, attr, value)
        machine.save(update_fields=["name", "site", "updated_at"])
        return machine

    def delete_machine(self, machine_id: UUID):
        get_object_or_404(Machine, id=machine_id).delete()

    def restore_machine(self, machine_id: UUID):
        machine = get_object_or_404(Machine.objects.deleted_set(), id=machine_id)
        try:
            with transaction.atomic():
                machine.undelete()
        except IntegrityError:
            raise HttpError(409, "Machine name already in use.") from None

    def issue_token(self, machine_id: UUID) -> Machine:
        machine = get_object_or_404(Machine, id=machine_id)
        token = secrets.token_urlsafe(32)
        machine.token_hash = hash_token(token)
        machine.revoked_at = None
        machine.save(update_fields=["token_hash", "revoked_at", "updated_at"])
        machine.token = token  # type: ignore[attr-defined]  # pyright: ignore[reportAttributeAccessIssue]
        return machine

    def revoke_token(self, machine_id: UUID) -> None:
        machine = get_object_or_404(Machine, id=machine_id)
        machine.token_hash = None
        machine.revoked_at = timezone.now()
        machine.save(update_fields=["token_hash", "revoked_at", "updated_at"])

    def send_command(
        self,
        operator: User,
        machine_id: UUID,
        command_type: Literal["start", "stop"],
        ldpe_pct: float | None = None,
    ):
        machine = Machine.objects.filter(
            revoked_at__isnull=True,
            token_hash__isnull=False,
            pk=machine_id,
        ).first()
        if not machine:
            raise HttpError(404, "Machine not found or token revoked.")

        if not MachineSession.objects.filter(
            machine=machine,
            operator=operator,
            ended_at__isnull=True,
            expires_at__gt=timezone.now(),
        ).exists():
            raise HttpError(403, "You do not have an active session for this machine.")

        heartbeat = cache.get(f"machine:{machine_id}:heartbeat")
        if heartbeat is None:
            raise HttpError(409, "Machine is offline.")

        status = heartbeat.get("status")
        if command_type == "start":
            if status not in (MachineStatus.done, MachineStatus.idle):
                raise HttpError(409, f"Cannot start while machine is {status}.")
            if ldpe_pct is None:
                raise HttpError(422, "ldpe_pct is required for start.")
            cmd = StartCommand(command_id=str(uuid.uuid4()), ldpe_pct=ldpe_pct)  # type: ignore[assignment]
        else:
            if status not in (MachineStatus.running, MachineStatus.unknown):
                raise HttpError(409, f"Cannot stop while machine is {status}.")
            cmd = StopCommand(command_id=str(uuid.uuid4()))  # type: ignore[assignment]

        layer = get_channel_layer()
        assert layer is not None, "CHANNEL_LAYERS is not configured"
        async_to_sync(layer.group_send)(
            f"machine_cmd_{machine_id}",
            {"type": "machine.command", "message": cmd.model_dump()},
        )
        return cmd.command_id

    async def stream_events(self, machine_id: UUID) -> AsyncGenerator[str]:
        layer = get_channel_layer()
        assert layer is not None, "CHANNEL_LAYERS is not configured"
        channel = await layer.new_channel()
        group_name = f"machine_{machine_id}"
        await layer.group_add(group_name, channel)

        try:
            yield ": connected\n\n"
            while True:
                try:
                    event = await asyncio.wait_for(layer.receive(channel), timeout=30)
                except TimeoutError:
                    yield ": keep-alive\n\n"
                    continue

                yield f"data: {json.dumps(event['message'])}\n\n"
        finally:
            await layer.group_discard(group_name, channel)
