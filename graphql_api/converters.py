"""Convert Django model instances to Strawberry types."""
from __future__ import annotations

from apps.memberships.models import Membership, MembershipRole
from apps.tenants.models import Tenant
from apps.users.models import User

from .types.common import MembershipType, RoleEnum, TenantType, UserType


def user_to_type(user: User) -> UserType:
    return UserType(
        id=str(user.id),  # type: ignore[arg-type]
        email=user.email,
        full_name=user.full_name,
    )


def tenant_to_type(tenant: Tenant) -> TenantType:
    return TenantType(
        id=str(tenant.id),  # type: ignore[arg-type]
        slug=tenant.slug,
        name=tenant.name,
    )


_ROLE_MAP = {
    MembershipRole.OWNER: RoleEnum.OWNER,
    MembershipRole.ADMIN: RoleEnum.ADMIN,
    MembershipRole.MEMBER: RoleEnum.MEMBER,
}


def membership_to_type(m: Membership) -> MembershipType:
    return MembershipType(
        id=str(m.id),  # type: ignore[arg-type]
        role=_ROLE_MAP[MembershipRole(m.role)],
        user=user_to_type(m.user),
        tenant=tenant_to_type(m.tenant),
    )


def role_enum_to_model(value: RoleEnum) -> MembershipRole:
    return MembershipRole(value.value)
