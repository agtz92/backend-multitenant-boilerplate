"""Shared GraphQL types."""
from __future__ import annotations

import enum

import strawberry


@strawberry.enum
class RoleEnum(enum.Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"


@strawberry.type
class UserType:
    id: strawberry.ID
    email: str
    full_name: str


@strawberry.type
class TenantType:
    id: strawberry.ID
    slug: str
    name: str


@strawberry.type
class MembershipType:
    id: strawberry.ID
    role: RoleEnum
    user: UserType
    tenant: TenantType


@strawberry.type
class AuthPayload:
    access_token: str
    refresh_token: str | None
    user: UserType


@strawberry.type
class GenericPayload:
    success: bool
    message: str | None = None
