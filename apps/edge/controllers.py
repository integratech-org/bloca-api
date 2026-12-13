from injector import inject
from ninja import File
from ninja import Form
from ninja import Status
from ninja import UploadedFile
from ninja_extra import api_controller
from ninja_extra import route

from apps.machines.models import Machine  # noqa: TC001

from .auth import machine_auth
from .schemas import BatchResultIn  # noqa: TC001
from .services import EdgeService  # noqa: TC001


@api_controller(
    "/edge",
    tags=["Edge"],
    auth=[machine_auth],
    use_unique_op_id=False,
)
class EdgeController:
    @inject
    def __init__(self, edge_service: EdgeService):
        self.edge_service = edge_service

    @route.put("/batches/{batch_id}/", response={204: None})
    def sync_batch(
        self,
        request,
        batch_id: str,
        payload: Form[BatchResultIn],
        readings: File[UploadedFile | None] = None,
        image: File[UploadedFile | None] = None,
    ):
        machine: Machine = request.auth

        self.edge_service.sync_batch(
            batch_id=batch_id,
            machine=machine,
            payload=payload,
            readings=readings,
            image=image,
        )

        return Status(204, None)
