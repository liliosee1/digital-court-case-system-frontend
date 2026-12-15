from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsAdministrator(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and
                    (request.user.is_superuser or request.user.role_name == 'administrator'))


class LookupPermission(BasePermission):
    allowed_roles = ()

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and
                    (request.user.is_superuser or request.user.role_name in self.allowed_roles))


class IsAdminRegistrar(LookupPermission):
    allowed_roles = ('administrator', 'registrar')


class IsAdminRegistrarJudge(LookupPermission):
    allowed_roles = ('administrator', 'registrar', 'judge')


class RolePermission(BasePermission):
    """Restricts access by role, mirroring the frontend's src/middleware.ts route table."""

    read_roles: tuple[str, ...] = ()
    write_roles: tuple[str, ...] = ()

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        role = request.user.role_name
        allowed = self.read_roles if request.method in SAFE_METHODS else self.write_roles
        return role in allowed


class CasePermission(RolePermission):
    read_roles = ('administrator', 'registrar', 'judge', 'advocate')
    write_roles = ('administrator', 'registrar')


class HearingPermission(RolePermission):
    read_roles = ('administrator', 'registrar', 'judge', 'advocate')
    write_roles = ('administrator', 'registrar', 'judge')


class PartyPermission(RolePermission):
    read_roles = ('registrar',)
    write_roles = ('registrar',)


class CourtroomPermission(RolePermission):
    read_roles = ('administrator',)
    write_roles = ('administrator',)


class UserPermission(RolePermission):
    read_roles = ('administrator',)
    write_roles = ('administrator',)


class ReportPermission(RolePermission):
    read_roles = ('administrator',)
    write_roles = ()
