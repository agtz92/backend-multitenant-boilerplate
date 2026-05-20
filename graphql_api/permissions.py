"""Strawberry permission classes."""
from __future__ import annotations

from typing import Any

from strawberry import BasePermission
from strawberry.types import Info

from apps.memberships.models import MembershipRole

from .context import GraphQLContext


class IsAuthenticated(BasePermission):
    message = "Authentication required."

    def has_permission(self, source: Any, info: Info, **kwargs: Any) -> bool:  # noqa: ARG002
        ctx: GraphQLContext = info.context
        return ctx.is_authenticated


class HasTenant(BasePermission):
    message = "An active tenant (X-Tenant-Slug) is required for this operation."

    def has_permission(self, source: Any, info: Info, **kwargs: Any) -> bool:  # noqa: ARG002
        ctx: GraphQLContext = info.context
        return ctx.is_authenticated and ctx.has_tenant


class IsTenantAdmin(BasePermission):
    message = "Tenant admin role required."

    def has_permission(self, source: Any, info: Info, **kwargs: Any) -> bool:  # noqa: ARG002
        ctx: GraphQLContext = info.context
        return (
            ctx.is_authenticated
            and ctx.has_tenant
            and ctx.membership is not None
            and ctx.membership.role in (MembershipRole.OWNER, MembershipRole.ADMIN)
        )


class IsTenantOwner(BasePermission):
    message = "Tenant owner role required."

    def has_permission(self, source: Any, info: Info, **kwargs: Any) -> bool:  # noqa: ARG002
        ctx: GraphQLContext = info.context
        return (
            ctx.is_authenticated
            and ctx.has_tenant
            and ctx.membership is not None
            and ctx.membership.role == MembershipRole.OWNER
        )
