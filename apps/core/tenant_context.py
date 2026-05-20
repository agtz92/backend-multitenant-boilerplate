"""Per-request tenant context.

The GraphQL view resolves the tenant from the ``X-Tenant-Slug`` header and
sets it here, before any resolver runs. Managers and signals read it back to
filter querysets automatically. Using a ContextVar makes the context safe
across async/await boundaries.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import TYPE_CHECKING, Iterator

if TYPE_CHECKING:
    from apps.tenants.models import Tenant
    from apps.users.models import User


_current_tenant: ContextVar["Tenant | None"] = ContextVar("current_tenant", default=None)
_current_user: ContextVar["User | None"] = ContextVar("current_user", default=None)


def get_current_tenant() -> "Tenant | None":
    return _current_tenant.get()


def set_current_tenant(tenant: "Tenant | None") -> None:
    _current_tenant.set(tenant)


def get_current_user() -> "User | None":
    return _current_user.get()


def set_current_user(user: "User | None") -> None:
    _current_user.set(user)


@contextmanager
def tenant_scope(tenant: "Tenant | None") -> Iterator[None]:
    token = _current_tenant.set(tenant)
    try:
        yield
    finally:
        _current_tenant.reset(token)


@contextmanager
def user_scope(user: "User | None") -> Iterator[None]:
    token = _current_user.set(user)
    try:
        yield
    finally:
        _current_user.reset(token)
