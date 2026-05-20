"""Mutating resolvers."""
from __future__ import annotations

import uuid

import strawberry
from asgiref.sync import sync_to_async
from strawberry.types import Info

from apps.authn.providers import get_auth_provider
from apps.authn.providers.base import AuthError
from apps.memberships.models import Membership, MembershipRole
from apps.realtime.pubsub import publish
from apps.tenants.models import Tenant
from apps.users.models import User

from .context import GraphQLContext
from .converters import (
    membership_to_type,
    role_enum_to_model,
    tenant_to_type,
    user_to_type,
)
from .permissions import HasTenant, IsAuthenticated, IsTenantAdmin, IsTenantOwner
from .types.common import (
    AuthPayload,
    GenericPayload,
    MembershipType,
    RoleEnum,
    TenantType,
    UserType,
)


def _membership_group(tenant_slug: str) -> str:
    return f"tenant.{tenant_slug}.memberships"


@strawberry.type
class Mutation:
    # ----- Auth ----------------------------------------------------------
    @strawberry.mutation
    async def signup(self, email: str, password: str, full_name: str = "") -> AuthPayload:
        provider = get_auth_provider()

        @sync_to_async
        def _do() -> AuthPayload:
            try:
                result = provider.signup(email=email, password=password, full_name=full_name)
            except AuthError as exc:
                raise Exception(str(exc)) from exc
            return AuthPayload(
                access_token=result.access_token,
                refresh_token=result.refresh_token,
                user=UserType(
                    id=result.user.id,
                    email=result.user.email,
                    full_name=result.user.full_name,
                ),
            )

        return await _do()

    @strawberry.mutation
    async def login(self, email: str, password: str) -> AuthPayload:
        provider = get_auth_provider()

        @sync_to_async
        def _do() -> AuthPayload:
            try:
                result = provider.login(email=email, password=password)
            except AuthError as exc:
                raise Exception(str(exc)) from exc
            return AuthPayload(
                access_token=result.access_token,
                refresh_token=result.refresh_token,
                user=UserType(
                    id=result.user.id,
                    email=result.user.email,
                    full_name=result.user.full_name,
                ),
            )

        return await _do()

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    async def logout(self, info: Info) -> GenericPayload:
        header = info.context.request.headers.get("Authorization", "")
        token = header.split(" ", 1)[1].strip() if " " in header else ""
        if token:
            get_auth_provider().logout(access_token=token)
        return GenericPayload(success=True)

    @strawberry.mutation
    async def request_password_reset(self, email: str) -> GenericPayload:
        get_auth_provider().request_password_reset(email=email)
        # Always succeed — don't leak whether the email exists.
        return GenericPayload(success=True)

    # ----- Tenants -------------------------------------------------------
    @strawberry.mutation(permission_classes=[IsAuthenticated])
    async def create_tenant(self, info: Info, slug: str, name: str) -> TenantType:
        ctx: GraphQLContext = info.context
        assert ctx.user is not None

        @sync_to_async
        def _do() -> TenantType:
            tenant = Tenant(id=uuid.uuid4(), slug=slug, name=name)
            tenant.full_clean()
            tenant.save()
            Membership.objects.create(
                user=ctx.user,
                tenant=tenant,
                role=MembershipRole.OWNER,
            )
            return tenant_to_type(tenant)

        return await _do()

    # ----- Memberships ---------------------------------------------------
    @strawberry.mutation(permission_classes=[IsTenantAdmin])
    async def invite_member(
        self,
        info: Info,
        email: str,
        role: RoleEnum = RoleEnum.MEMBER,
    ) -> MembershipType:
        ctx: GraphQLContext = info.context
        assert ctx.user is not None
        assert ctx.tenant is not None

        @sync_to_async
        def _do() -> MembershipType:
            # Minimal invite flow: create a User shell if needed, then a
            # Membership. A real provider would email a magic link instead.
            user, _ = User.objects.get_or_create(
                email=email.strip().lower(),
                defaults={"id": uuid.uuid4(), "full_name": ""},
            )
            membership, created = Membership.objects.get_or_create(
                user=user,
                tenant=ctx.tenant,
                defaults={"role": role_enum_to_model(role), "invited_by": ctx.user},
            )
            if not created:
                # Already a member — promote / demote to the requested role.
                membership.role = role_enum_to_model(role)
                membership.save(update_fields=["role", "updated_at"])
            return membership_to_type(membership)

        result = await _do()
        await publish(
            _membership_group(ctx.tenant.slug),
            "MEMBER_ADDED",
            {"membership_id": result.id, "email": email, "role": role.value},
        )
        return result

    @strawberry.mutation(permission_classes=[IsTenantAdmin])
    async def change_member_role(
        self,
        info: Info,
        membership_id: strawberry.ID,
        role: RoleEnum,
    ) -> MembershipType:
        ctx: GraphQLContext = info.context
        assert ctx.tenant is not None

        @sync_to_async
        def _do() -> MembershipType:
            membership = Membership.objects.select_related("user", "tenant").get(
                id=membership_id, tenant=ctx.tenant
            )
            membership.role = role_enum_to_model(role)
            membership.save(update_fields=["role", "updated_at"])
            return membership_to_type(membership)

        result = await _do()
        await publish(
            _membership_group(ctx.tenant.slug),
            "MEMBER_ROLE_CHANGED",
            {"membership_id": str(membership_id), "role": role.value},
        )
        return result

    @strawberry.mutation(permission_classes=[IsTenantAdmin])
    async def remove_member(
        self,
        info: Info,
        membership_id: strawberry.ID,
    ) -> GenericPayload:
        ctx: GraphQLContext = info.context
        assert ctx.tenant is not None
        assert ctx.user is not None

        @sync_to_async
        def _do() -> bool:
            membership = Membership.objects.select_related("user").get(
                id=membership_id, tenant=ctx.tenant
            )
            # Block removing the last owner — a tenant without an owner is
            # orphaned and unmanageable.
            if membership.role == MembershipRole.OWNER:
                remaining_owners = (
                    Membership.objects.filter(tenant=ctx.tenant, role=MembershipRole.OWNER)
                    .exclude(id=membership.id)
                    .exists()
                )
                if not remaining_owners:
                    raise Exception("Cannot remove the last owner of a tenant.")
            membership.delete()
            return True

        success = await _do()
        await publish(
            _membership_group(ctx.tenant.slug),
            "MEMBER_REMOVED",
            {"membership_id": str(membership_id)},
        )
        return GenericPayload(success=success)

    # ----- Tenant settings (owner-only example) --------------------------
    @strawberry.mutation(permission_classes=[IsTenantOwner])
    async def rename_tenant(self, info: Info, name: str) -> TenantType:
        ctx: GraphQLContext = info.context
        assert ctx.tenant is not None

        @sync_to_async
        def _do() -> TenantType:
            ctx.tenant.name = name
            ctx.tenant.save(update_fields=["name", "updated_at"])
            return tenant_to_type(ctx.tenant)

        return await _do()
