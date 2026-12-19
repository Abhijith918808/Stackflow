from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import User


class IsCompanyMember(BasePermission):
    """The user is logged in and belongs to a company."""

    message = "You must belong to a company to use this endpoint."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.company_id)


class IsAdmin(BasePermission):
    """Only company admins."""

    def has_permission(self, request, view):
        return request.user.role == User.Role.ADMIN


class IsManagerOrReadOnly(BasePermission):
    """Everyone in the company can read. Only Admin and Manager can change data."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return request.user.role in (User.Role.ADMIN, User.Role.MANAGER)

class IsAdminOrManager(BasePermission):
    message = "Only admins and managers can view reports."

    def has_permission(self, request, view):
        return request.user.role in (User.Role.ADMIN, User.Role.MANAGER)