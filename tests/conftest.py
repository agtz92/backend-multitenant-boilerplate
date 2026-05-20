"""Shared pytest fixtures."""
from __future__ import annotations

import uuid
from typing import Any

import pytest
from django.test import AsyncClient

from apps.authn.providers import get_auth_provider
from apps.memberships.models import Membership, MembershipRole
from apps.tenants.models import Tenant
from apps.users.models import User


@pytest.fixture
def user_factory(db) -> Any:  # noqa: ARG001
    def _make(email: str | None = None, password: str = "password123") -> tuple[User, str]:
        email = email or f"user-{uuid.uuid4().hex[:8]}@example.com"
        result = get_auth_provider().signup(email=email, password=password)
        user = User.objects.get(id=result.user.id)
        return user, result.access_token

    return _make


@pytest.fixture
def tenant_factory(db) -> Any:  # noqa: ARG001
    def _make(slug: str | None = None, name: str | None = None) -> Tenant:
        slug = slug or f"t-{uuid.uuid4().hex[:8]}"
        return Tenant.objects.create(slug=slug, name=name or slug.title())

    return _make


@pytest.fixture
def membership_factory(db) -> Any:  # noqa: ARG001
    def _make(
        *,
        user: User,
        tenant: Tenant,
        role: str = MembershipRole.MEMBER,
    ) -> Membership:
        return Membership.objects.create(user=user, tenant=tenant, role=role)

    return _make


@pytest.fixture
def gql_client() -> Any:
    """Async Django client wired to the GraphQL endpoint."""
    return AsyncClient()


async def graphql(
    client: AsyncClient,
    query: str,
    variables: dict[str, Any] | None = None,
    *,
    token: str | None = None,
    tenant_slug: str | None = None,
) -> dict[str, Any]:
    headers = {}
    if token:
        headers["HTTP_AUTHORIZATION"] = f"Bearer {token}"
    if tenant_slug:
        headers["HTTP_X_TENANT_SLUG"] = tenant_slug
    response = await client.post(
        "/graphql/",
        data={"query": query, "variables": variables or {}},
        content_type="application/json",
        **headers,
    )
    return response.json()
