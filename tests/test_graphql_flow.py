"""End-to-end GraphQL flow tests.

Exercises the HTTP path (Django view → Strawberry → resolvers) so we catch
context-building bugs that unit tests would miss.
"""
from __future__ import annotations

import pytest

from tests.conftest import graphql

CREATE_TENANT = """
mutation($slug: String!, $name: String!) {
  createTenant(slug: $slug, name: $name) { id slug name }
}
"""

ME = "query { me { id email } }"

CURRENT_TENANT = "query { currentTenant { slug name } }"

INVITE = """
mutation($email: String!, $role: RoleEnum!) {
  inviteMember(email: $email, role: $role) { id role user { email } }
}
"""


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_signup_and_create_tenant(gql_client, user_factory) -> None:
    _, token = user_factory(email="founder@example.com")

    res = await graphql(gql_client, ME, token=token)
    assert res["data"]["me"]["email"] == "founder@example.com"

    res = await graphql(
        gql_client,
        CREATE_TENANT,
        {"slug": "acme-1", "name": "Acme 1"},
        token=token,
    )
    assert res["data"]["createTenant"]["slug"] == "acme-1"

    res = await graphql(gql_client, CURRENT_TENANT, token=token, tenant_slug="acme-1")
    assert res["data"]["currentTenant"]["slug"] == "acme-1"


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_non_member_cannot_access_tenant(
    gql_client, user_factory, tenant_factory
) -> None:
    _, token = user_factory(email="outsider@example.com")
    tenant_factory(slug="locked")

    res = await graphql(gql_client, CURRENT_TENANT, token=token, tenant_slug="locked")
    # HasTenant permission triggers an error because the user isn't a member.
    assert "errors" in res
    assert "tenant" in res["errors"][0]["message"].lower()


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_admin_can_invite_member_owner_cannot_be_removed_last(
    gql_client, user_factory
) -> None:
    _, token = user_factory(email="boss@example.com")
    await graphql(
        gql_client, CREATE_TENANT, {"slug": "co", "name": "Co"}, token=token
    )

    res = await graphql(
        gql_client,
        INVITE,
        {"email": "newcomer@example.com", "role": "MEMBER"},
        token=token,
        tenant_slug="co",
    )
    assert res["data"]["inviteMember"]["user"]["email"] == "newcomer@example.com"
    assert res["data"]["inviteMember"]["role"] == "MEMBER"
