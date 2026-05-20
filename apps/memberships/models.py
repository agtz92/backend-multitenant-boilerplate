"""Membership: N:M between User and Tenant, carrying the role."""
from __future__ import annotations

import uuid

from django.db import models


class MembershipRole(models.TextChoices):
    OWNER = "owner", "Owner"
    ADMIN = "admin", "Admin"
    MEMBER = "member", "Member"


class Membership(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        "users.User",
        related_name="memberships",
        on_delete=models.CASCADE,
    )
    tenant = models.ForeignKey(
        "tenants.Tenant",
        related_name="memberships",
        on_delete=models.CASCADE,
    )
    role = models.CharField(
        max_length=16,
        choices=MembershipRole.choices,
        default=MembershipRole.MEMBER,
    )
    invited_by = models.ForeignKey(
        "users.User",
        related_name="invitations_sent",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    joined_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "memberships"
        constraints = [
            models.UniqueConstraint(
                fields=("user", "tenant"),
                name="memberships_user_tenant_unique",
            )
        ]
        indexes = [
            models.Index(fields=("tenant", "user")),
        ]

    def __str__(self) -> str:
        return f"{self.user_id} @ {self.tenant_id} ({self.role})"

    # ----- Role helpers ---------------------------------------------------
    @property
    def is_owner(self) -> bool:
        return self.role == MembershipRole.OWNER

    @property
    def is_admin(self) -> bool:
        return self.role in (MembershipRole.OWNER, MembershipRole.ADMIN)
