"""Idempotent seed command for local development.

Creates two tenants (``acme`` and ``globex``), three users, and a set of
memberships so the tenant switcher has something interesting to show.

  acme:    alice (owner), bob (member),   carol (member)
  globex:  bob   (owner), carol (admin)

Login passwords are all ``password123`` (local provider only).
"""
from __future__ import annotations

import uuid
from typing import Any

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.authn.models import LocalCredential
from apps.memberships.models import Membership, MembershipRole
from apps.tenants.models import Tenant
from apps.users.models import User

DEMO_PASSWORD = "password123"

USERS: list[dict[str, str]] = [
    {"email": "alice@example.com", "full_name": "Alice Owner"},
    {"email": "bob@example.com", "full_name": "Bob Both"},
    {"email": "carol@example.com", "full_name": "Carol Member"},
]

TENANTS: list[dict[str, str]] = [
    {"slug": "acme", "name": "Acme Corp"},
    {"slug": "globex", "name": "Globex Industries"},
]

MEMBERSHIPS: list[tuple[str, str, str]] = [
    ("alice@example.com", "acme", MembershipRole.OWNER),
    ("bob@example.com", "acme", MembershipRole.MEMBER),
    ("carol@example.com", "acme", MembershipRole.MEMBER),
    ("bob@example.com", "globex", MembershipRole.OWNER),
    ("carol@example.com", "globex", MembershipRole.ADMIN),
]


class Command(BaseCommand):
    help = "Seed the database with demo tenants, users, and memberships."

    def handle(self, *args: Any, **options: Any) -> None:  # noqa: ARG002
        with transaction.atomic():
            users_by_email = self._seed_users()
            tenants_by_slug = self._seed_tenants()
            self._seed_memberships(users_by_email, tenants_by_slug)

        self.stdout.write(self.style.SUCCESS("✔ Seed complete."))
        self.stdout.write("")
        self.stdout.write("Demo credentials (password: password123):")
        for u in USERS:
            self.stdout.write(f"  - {u['email']}")
        self.stdout.write("")
        self.stdout.write("Tenants:")
        for t in TENANTS:
            self.stdout.write(f"  - /t/{t['slug']} ({t['name']})")

    # ----- helpers --------------------------------------------------------
    def _seed_users(self) -> dict[str, User]:
        result: dict[str, User] = {}
        for spec in USERS:
            user, _ = User.objects.get_or_create(
                email=spec["email"],
                defaults={"id": uuid.uuid4(), "full_name": spec["full_name"]},
            )
            credential, _ = LocalCredential.objects.get_or_create(user=user)
            credential.set_password(DEMO_PASSWORD)
            credential.save()
            result[spec["email"]] = user
        return result

    def _seed_tenants(self) -> dict[str, Tenant]:
        result: dict[str, Tenant] = {}
        for spec in TENANTS:
            tenant, _ = Tenant.objects.get_or_create(
                slug=spec["slug"],
                defaults={"id": uuid.uuid4(), "name": spec["name"]},
            )
            result[spec["slug"]] = tenant
        return result

    def _seed_memberships(
        self,
        users_by_email: dict[str, User],
        tenants_by_slug: dict[str, Tenant],
    ) -> None:
        for email, slug, role in MEMBERSHIPS:
            user = users_by_email[email]
            tenant = tenants_by_slug[slug]
            Membership.objects.update_or_create(
                user=user,
                tenant=tenant,
                defaults={"role": role},
            )
