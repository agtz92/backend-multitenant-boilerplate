"""Read-only resolvers."""
from __future__ import annotations

from typing import List

import strawberry
from asgiref.sync import sync_to_async
from strawberry.types import Info

from apps.memberships.models import Membership

from .context import GraphQLContext
from .converters import membership_to_type, tenant_to_type, user_to_type
from .permissions import HasTenant, IsAuthenticated
from .types.common import MembershipType, TenantType, UserType


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[IsAuthenticated])
    async def me(self, info: Info) -> UserType:
        ctx: GraphQLContext = info.context
        assert ctx.user is not None
        return user_to_type(ctx.user)

    @strawberry.field(permission_classes=[IsAuthenticated])
    async def my_tenants(self, info: Info) -> List[TenantType]:
        ctx: GraphQLContext = info.context
        assert ctx.user is not None

        @sync_to_async
        def _list() -> list[TenantType]:
            qs = Membership.objects.filter(user=ctx.user).select_related("tenant").order_by(
                "tenant__name"
            )
            return [tenant_to_type(m.tenant) for m in qs]

        return await _list()

    @strawberry.field(permission_classes=[HasTenant])
    async def current_tenant(self, info: Info) -> TenantType:
        ctx: GraphQLContext = info.context
        assert ctx.tenant is not None
        return tenant_to_type(ctx.tenant)

    @strawberry.field(permission_classes=[HasTenant])
    async def tenant_members(self, info: Info) -> List[MembershipType]:
        ctx: GraphQLContext = info.context
        assert ctx.tenant is not None

        @sync_to_async
        def _list() -> list[MembershipType]:
            qs = (
                Membership.objects.filter(tenant=ctx.tenant)
                .select_related("user", "tenant")
                .order_by("user__email")
            )
            return [membership_to_type(m) for m in qs]

        return await _list()
