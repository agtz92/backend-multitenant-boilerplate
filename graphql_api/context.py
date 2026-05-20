"""GraphQL execution context.

Each request goes through ``build_context``:

1. Read ``request.auth_user`` (set by ``JWTAuthenticationMiddleware``).
2. Load (or upsert) the corresponding ``users.User`` row.
3. Resolve the active tenant from the ``X-Tenant-Slug`` header.
4. Validate that the user has a membership on the tenant.
5. Bind both to ``tenant_context`` ContextVars so ``TenantAwareManager``
   filters all subsequent queries automatically.

The shape returned here is what resolvers receive via ``info.context``.
"""
from __future__ import annotations

from dataclasses import dataclass

from asgiref.sync import sync_to_async
from django.http import HttpRequest

from apps.authn.providers.base import AuthenticatedUser
from apps.core.tenant_context import set_current_tenant, set_current_user
from apps.memberships.models import Membership
from apps.tenants.models import Tenant
from apps.users.models import User


@dataclass
class GraphQLContext:
    request: HttpRequest
    user: User | None
    tenant: Tenant | None
    membership: Membership | None

    @property
    def is_authenticated(self) -> bool:
        return self.user is not None

    @property
    def has_tenant(self) -> bool:
        return self.tenant is not None and self.membership is not None


@sync_to_async
def _load_user(auth_user: AuthenticatedUser) -> User:
    """Upsert the local mirror row for an authenticated identity.

    In Supabase mode the JWT ``sub`` is the canonical id; the local row is
    just a foreign-key anchor for everything else in this service.
    """
    user, created = User.objects.get_or_create(
        id=auth_user.id,
        defaults={"email": auth_user.email, "full_name": auth_user.full_name},
    )
    if not created and (user.email != auth_user.email or user.full_name != auth_user.full_name):
        user.email = auth_user.email or user.email
        user.full_name = auth_user.full_name or user.full_name
        user.save(update_fields=["email", "full_name", "updated_at"])
    return user


@sync_to_async
def _resolve_tenant(slug: str, user: User) -> tuple[Tenant | None, Membership | None]:
    try:
        tenant = Tenant.objects.get(slug=slug)
    except Tenant.DoesNotExist:
        return None, None
    membership = Membership.objects.filter(user=user, tenant=tenant).first()
    if membership is None:
        return tenant, None  # tenant exists but user has no access
    return tenant, membership


async def build_context(request: HttpRequest) -> GraphQLContext:
    auth_user: AuthenticatedUser | None = getattr(request, "auth_user", None)
    user: User | None = None
    tenant: Tenant | None = None
    membership: Membership | None = None

    if auth_user is not None:
        user = await _load_user(auth_user)
        set_current_user(user)
        slug = request.headers.get("X-Tenant-Slug", "").strip()
        if slug:
            tenant, membership = await _resolve_tenant(slug, user)
            # Only bind the tenant in scope if the user actually belongs to it,
            # otherwise TenantAwareManager would expose someone else's rows.
            if membership is not None:
                set_current_tenant(tenant)

    return GraphQLContext(request=request, user=user, tenant=tenant, membership=membership)
