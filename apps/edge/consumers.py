from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.core.cache import cache
from pydantic import ValidationError

from .messages import HeartbeatMessage
from .messages import TelemetryMessage


class EdgeConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.machine = self.scope["machine"]  # pyright: ignore[reportGeneralTypeIssues]
        self.group_name = f"machine_{self.machine.id}"

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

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
            await self.channel_layer.group_send(
                self.group_name,
                {"type": "machine.heartbeat", "message": msg.model_dump()},
            )
        elif content.get("type") == "telemetry":
            try:
                msg = TelemetryMessage.model_validate(content)
            except ValidationError as exc:
                await self.send_json({"error": exc.errors()})
                return

            await self.channel_layer.group_send(
                self.group_name,
                {"type": "machine.telemetry", "message": msg.model_dump()},
            )

    async def machine_heartbeat(self, event):
        pass

    async def machine_telemetry(self, event):
        pass
