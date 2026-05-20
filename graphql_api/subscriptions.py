"""GraphQL subscriptions.

Only exercised when ``ENABLE_REALTIME=true``. Without the flag the schema
still compiles (the field is registered) but ``pubsub.subscribe`` becomes a
no-op so consumers simply never receive events.
"""
from __future__ import annotations

from typing import AsyncIterator

import strawberry
from strawberry.types import Info

from apps.realtime.pubsub import subscribe

from .context import GraphQLContext
from .permissions import IsAuthenticated


@strawberry.type
class MembershipEvent:
    event_type: str  # "MEMBER_ADDED" | "MEMBER_REMOVED" | "MEMBER_ROLE_CHANGED"
    tenant_slug: str
    membership_id: strawberry.ID | None = None
    email: str | None = None
    role: str | None = None


@strawberry.type
class Subscription:
    @strawberry.subscription(permission_classes=[IsAuthenticated])
    async def membership_changed(
        self,
        info: Info,
        tenant_slug: str,
    ) -> AsyncIterator[MembershipEvent]:
        ctx: GraphQLContext = info.context
        # Bare auth check; we don't require the tenant header on subscriptions
        # because the client passes the slug as an argument.
        assert ctx.user is not None

        group = f"tenant.{tenant_slug}.memberships"
        async for message in subscribe(group):
            payload = message.get("payload") or {}
            yield MembershipEvent(
                event_type=message["event_type"],
                tenant_slug=tenant_slug,
                membership_id=payload.get("membership_id"),
                email=payload.get("email"),
                role=payload.get("role"),
            )
