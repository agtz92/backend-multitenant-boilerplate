"""Tenant-aware model managers.

Any model that owns a ``tenant`` ForeignKey should use ``TenantAwareManager``
as its default manager. ``get_queryset()`` automatically restricts results to
the active tenant. Code paths that legitimately need to bypass the filter
(seeders, migrations, cross-tenant admin tasks) should use ``all_tenants()``.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from django.db import models

from apps.core.tenant_context import get_current_tenant

if TYPE_CHECKING:
    from django.db.models import QuerySet


class TenantAwareManager(models.Manager):
    """Restricts queries to the active tenant from ``tenant_context``."""

    def get_queryset(self) -> "QuerySet[Any]":  # type: ignore[override]
        qs = super().get_queryset()
        tenant = get_current_tenant()
        if tenant is None:
            # No tenant in scope → return empty queryset to fail closed.
            return qs.none()
        return qs.filter(tenant_id=tenant.id)

    def all_tenants(self) -> "QuerySet[Any]":
        """Escape hatch: return rows across all tenants (no implicit filter)."""
        return super().get_queryset()
