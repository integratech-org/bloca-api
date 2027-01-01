from injector import inject
from ninja import File  # noqa: TC002
from ninja import Query  # noqa: TC002
from ninja.responses import Status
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

from config.auth import x_session_token_auth
from config.permissions import HasPermission

from .filters import UserFilterSchema  # noqa: TC001
from .schemas import MeOut
from .schemas import MeUpdateIn
from .schemas import UserCreateIn
from .schemas import UserCreateOut
from .schemas import UserOut
from .services import UsersService  # noqa: TC001
from .validators import AvatarUpload  # noqa: TC001


@api_controller(
    "/users",
    tags=["Users"],
    auth=[x_session_token_auth, django_auth],
    use_unique_op_id=False,
)
class UsersController:
    @inject
    def __init__(self, users_service: UsersService):
        self.users_service = users_service

    @route.get(
        "/",
        response=PaginatedResponseSchema[UserOut],
        permissions=[HasPermission("view_user")],
    )
    @paginate(PageNumberPaginationExtra, page_size=25)
    @ordering(
        Ordering,
        ordering_fields=["email", "first_name", "last_name", "date_joined"],
    )
    @searching(
        Searching, search_fields=["email", "first_name", "last_name", "username"]
    )
    def get_users(self, filters: Query[UserFilterSchema]):
        return self.users_service.list_users(filters)

    @route.get("/me/", response={200: MeOut})
    def get_me(self, request):
        return Status(200, request.auth)

    @route.patch("/me/", response={200: MeOut})
    def update_me(self, request, payload: MeUpdateIn):
        return Status(200, self.users_service.update_me(request.auth, payload))

    @route.post("/me/avatar/", response={200: MeOut})
    def upload_me_avatar(self, request, file: File[AvatarUpload]):
        return Status(200, self.users_service.upload_me_avatar(request.auth, file))

    @route.delete("/me/avatar/", response={200: None})
    def delete_me_avatar(self, request):
        return Status(200, self.users_service.delete_me_avatar(request.auth))

    @route.get(
        "/{user_id}/", response={200: UserOut}, permissions=[HasPermission("view_user")]
    )
    def get_user(self, user_id: int):
        return Status(200, self.users_service.get_user(user_id))

    @route.post(
        "/{user_id}/disable/",
        response={204: None},
        permissions=[HasPermission("disable_user")],
    )
    def disable_user(self, user_id: int):
        self.users_service.disable_user(user_id)
        return Status(204, None)

    @route.post(
        "/{user_id}/enable/",
        response={204: None},
        permissions=[HasPermission("enable_user")],
    )
    def enable_user(self, user_id: int):
        self.users_service.enable_user(user_id)
        return Status(204, None)

    @route.delete(
        "/{user_id}/", response={204: None}, permissions=[HasPermission("delete_user")]
    )
    def delete_user(self, user_id: int):
        self.users_service.delete_user(user_id)
        return Status(204, None)

    @route.post(
        "/{user_id}/restore/",
        response={204: None},
        permissions=[HasPermission("restore_user")],
    )
    def restore_user(self, user_id: int):
        self.users_service.restore_user(user_id)
        return Status(204, None)

    @route.post(
        "/", response={201: UserCreateOut}, permissions=[HasPermission("add_user")]
    )
    def create_user(self, payload: UserCreateIn):
        user = self.users_service.create_user(payload)
        return Status(201, user)

    @route.post(
        "/{user_id}/avatar/",
        response={200: UserOut},
        permissions=[HasPermission("change_user")],
    )
    def upload_avatar(self, user_id: int, file: File[AvatarUpload]):
        return Status(200, self.users_service.upload_avatar(user_id, file))

    @route.delete(
        "/{user_id}/avatar/",
        response={204: None},
        permissions=[HasPermission("change_user")],
    )
    def delete_avatar(self, user_id: int):
        self.users_service.delete_avatar(user_id)
        return Status(204, None)
