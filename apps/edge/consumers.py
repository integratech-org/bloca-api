from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
from pydantic import ValidationError

from apps.machines.models import MachineSession

from .messages import CommandAckMessage
from .messages import HeartbeatMessage
from .messages import MachineStatus
from .messages import TelemetryMessage


class EdgeConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.machine = self.scope["machine"]  # pyright: ignore[reportGeneralTypeIssues]
        self.machine_group_name = f"machine_{self.machine.id}"  # only for SSE
        self.machine_cmd_group_name = (
            f"machine_cmd_{self.machine.id}"  # commands, edge only
        )

        await self.channel_layer.group_add(self.machine_group_name, self.channel_name)
        await self.channel_layer.group_add(
            self.machine_cmd_group_name, self.channel_name
        )
        await self.accept()

    async def disconnect(self, code):
        await self.channel_layer.group_discard(
            self.machine_group_name, self.channel_name
        )
        await self.channel_layer.group_discard(
            self.machine_cmd_group_name, self.channel_name
        )

    async def receive_json(self, content, **kwargs):
        if content.get("type") == "heartbeat":
            try:
                msg = HeartbeatMessage.model_validate(content)
            except ValidationError as exc:
                await self.send_json({"error": exc.errors()})
                return

            await cache.aset(
                f"machine:{self.machine.id}:heartbeat",
                msg.payload.model_dump(mode="json"),
                timeout=15,
            )

            # a running machine keep session machine alive
            if msg.payload.status == MachineStatus.running:
                await MachineSession.objects.filter(
                    machine_id=self.machine.id,
                    ended_at__isnull=True,
                    expires_at__gt=timezone.now(),
                ).aupdate(expires_at=timezone.now() + settings.MACHINE_SESSION_TTL)

            await self.channel_layer.group_send(
                self.machine_group_name,
                {"type": "machine.heartbeat", "message": msg.model_dump()},
            )
        elif content.get("type") == "telemetry":
            try:
                msg = TelemetryMessage.model_validate(content)
            except ValidationError as exc:
                await self.send_json({"error": exc.errors()})
                return

            await self.channel_layer.group_send(
                self.machine_group_name,
                {"type": "machine.telemetry", "message": msg.model_dump()},
            )
        elif content.get("type") == "command_ack":
            try:
                msg = CommandAckMessage.model_validate(content)
            except ValidationError as exc:
                await self.send_json({"error": exc.errors()})
                return

            await self.channel_layer.group_send(
                self.machine_group_name,
                {"type": "machine.command_ack", "message": msg.model_dump()},
            )

    async def machine_heartbeat(self, event):
        pass

    async def machine_telemetry(self, event):
        pass

    async def machine_command(self, event):
        await self.send_json(event["message"])

    async def machine_command_ack(self, event):
        pass
