from uuid import UUID  # noqa: TC003

from django.http import StreamingHttpResponse
from django.shortcuts import aget_object_or_404
from injector import inject
from ninja import Query
from ninja import Status
from ninja.security import django_auth
from ninja_extra import api_controller
from ninja_extra import paginate
from ninja_extra import route
from ninja_extra.ordering import Ordering
from ninja_extra.ordering import ordering
from ninja_extra.pagination import PageNumberPaginationExtra
from ninja_extra.pagination import PaginatedResponseSchema
from ninja_extra.searching import Searching
from ninja_extra.searching import searching

from apps.common.schemas import ErrorOut
from config.auth import x_session_token_auth
from config.permissions import HasPermission

from .filters import MachineFilterSchema  # noqa: TC001
from .models import Machine
from .schemas import ClaimMachineSessionIn
from .schemas import CommandOut
from .schemas import MachineCreateIn
from .schemas import MachineCreateOut
from .schemas import MachineIssueTokenOut
from .schemas import MachineOut
from .schemas import MachineSelectOut
from .schemas import MachineSessionOut
from .schemas import MachineUpdateIn
from .schemas import MachineUpdateOut
from .schemas import StartCommandIn
from .services import MachineService  # noqa: TC001


@api_controller(
    "/machines",
    tags=["Machines"],
    auth=[x_session_token_auth, django_auth],
    use_unique_op_id=False,
)
class MachineController:
    @inject
    def __init__(self, machines_service: MachineService):
        self.machines_service = machines_service

    @route.get(
        "/",
        response=PaginatedResponseSchema[MachineOut],
        permissions=[HasPermission("view_machine")],
    )
    @paginate(PageNumberPaginationExtra, page_size=25)
    @ordering(
        Ordering,
        ordering_fields=["name", "created_at"],
    )
    @searching(Searching, search_fields=["name", "site"])
    def get_machines(self, filters: Query[MachineFilterSchema]):
        return self.machines_service.list_machines(filters)

    @route.get(
        "/selectable/",
        response=list[MachineSelectOut],
        permissions=[HasPermission("operate_machine")],
    )
    def get_selectable_machines(self, request):
        return self.machines_service.list_selectable_machines(operator=request.auth)

    @route.get(
        "/session/",
        response={200: MachineSessionOut, 204: None},
        permissions=[HasPermission("operate_machine")],
    )
    def get_current_session(self, request):
        session = self.machines_service.get_current_session(operator=request.auth)
        if session:
            return Status(200, session)
        return Status(204, None)

    @route.post(
        "/session/",
        response={200: MachineSessionOut, 404: ErrorOut, 409: ErrorOut},
        permissions=[HasPermission("operate_machine")],
    )
    def claim_machine_session(self, request, payload: ClaimMachineSessionIn):
        return Status(
            200,
            self.machines_service.claim_machine_session(
                request.auth, payload.machine_id
            ),
        )

    @route.delete(
        "/session/",
        response={204: None},
        permissions=[HasPermission("operate_machine")],
    )
    def end_machine_session(self, request):
        self.machines_service.end_machine_session(operator=request.auth)
        return Status(204, None)

    @route.post(
        "/",
        response={201: MachineCreateOut},
        permissions=[HasPermission("add_machine")],
    )
    def create_machine(self, payload: MachineCreateIn):
        return Status(201, self.machines_service.create_machine(payload))

    @route.delete(
        "/{machine_id}/session/",
        response={204: None},
        permissions=[HasPermission("force_end_machine_session")],
    )
    def force_end_machine_session(self, machine_id: UUID):
        self.machines_service.force_end_machine_session(machine_id)
        return Status(204, None)

    @route.get(
        "/{machine_id}/",
        response={200: MachineOut},
        permissions=[HasPermission("view_machine")],
    )
    def get_machine(self, machine_id: UUID):
        return self.machines_service.get_machine(machine_id)

    @route.patch(
        "/{machine_id}/",
        response={200: MachineUpdateOut},
        permissions=[HasPermission("change_machine")],
    )
    def update_machine(self, machine_id: UUID, payload: MachineUpdateIn):
        return Status(200, self.machines_service.update_machine(machine_id, payload))

    @route.delete(
        "/{machine_id}/",
        response={204: None},
        permissions=[HasPermission("delete_machine")],
    )
    def delete_machine(self, machine_id: UUID):
        self.machines_service.delete_machine(machine_id)
        return Status(204, None)

    @route.post(
        "/{machine_id}/restore/",
        response={204: None},
        permissions=[HasPermission("restore_machine")],
    )
    def restore_machine(self, machine_id: UUID):
        self.machines_service.restore_machine(machine_id)
        return Status(204, None)

    @route.post(
        "/{machine_id}/token/",
        response={200: MachineIssueTokenOut},
        permissions=[HasPermission("issue_machine_token")],
    )
    def issue_token(self, machine_id: UUID):
        return Status(200, self.machines_service.issue_token(machine_id))

    @route.post(
        "/{machine_id}/token/revoke/",
        response={204: None},
        permissions=[HasPermission("revoke_machine_token")],
    )
    def revoke_token(self, machine_id: UUID):
        self.machines_service.revoke_token(machine_id)
        return Status(204, None)

    @route.post(
        "/{machine_id}/commands/start/",
        response={202: CommandOut, 403: ErrorOut, 404: ErrorOut, 409: ErrorOut},
        permissions=[HasPermission("operate_machine")],
    )
    def start_machine(self, request, machine_id: UUID, payload: StartCommandIn):
        return Status(
            202,
            self.machines_service.send_command(
                operator=request.auth,
                machine_id=machine_id,
                command_type="start",
                ldpe_pct=payload.ldpe_pct,
            ),
        )

    @route.post(
        "/{machine_id}/commands/stop/",
        response={202: CommandOut, 403: ErrorOut, 404: ErrorOut, 409: ErrorOut},
        permissions=[HasPermission("operate_machine")],
    )
    def stop_machine(self, request, machine_id: UUID):
        return Status(
            202,
            self.machines_service.send_command(
                operator=request.auth,
                machine_id=machine_id,
                command_type="stop",
            ),
        )

    @route.get("/{machine_id}/events/", permissions=[HasPermission("stream_machine")])
    async def stream(self, machine_id: UUID):
        machine = await aget_object_or_404(Machine, id=machine_id)
        res = StreamingHttpResponse(
            self.machines_service.stream_events(machine.id),
            content_type="text/event-stream",
        )
        res["Cache-Control"] = "no-cache"
        res["X-Accel-Buffering"] = "no"
        return res
