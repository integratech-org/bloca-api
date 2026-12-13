from ninja_extra import permissions
from rolepermissions.checkers import has_object_permission
from rolepermissions.checkers import has_permission
from rolepermissions.checkers import has_role


class HasRole(permissions.BasePermission):
    def __init__(self, *roles):
        self.roles = roles

    def has_permission(self, request, controller):
        return bool(request.auth and has_role(request.auth, list(self.roles)))  # pyright: ignore[reportAttributeAccessIssue]


class HasPermission(permissions.BasePermission):
    def __init__(self, permission_name):
        self.permission_name = permission_name

    def has_permission(self, request, controller):
        return bool(request.auth and has_permission(request.auth, self.permission_name))  # pyright: ignore[reportAttributeAccessIssue]


class HasObjectPermission(permissions.BasePermission):
    def __init__(self, checker_name):
        self.checker_name = checker_name

    def has_permission(self, request, controller):
        return request.auth is not None  # pyright: ignore[reportAttributeAccessIssue]

    def has_object_permission(self, request, controller, obj):
        return has_object_permission(self.checker_name, request.auth, obj)  # pyright: ignore[reportAttributeAccessIssue]
