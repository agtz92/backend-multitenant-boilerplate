"""Local credential storage.

Used ONLY when ``AUTH_PROVIDER=local``: a salted password hash + email/user
binding for the mock provider. In production this app contributes no rows
(``LocalCredential`` simply has no entries because Supabase manages auth).
"""
from __future__ import annotations

import uuid

from django.contrib.auth.hashers import check_password, make_password
from django.db import models


class LocalCredential(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        "users.User",
        related_name="local_credential",
        on_delete=models.CASCADE,
    )
    password_hash = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "local_credentials"

    def set_password(self, raw_password: str) -> None:
        self.password_hash = make_password(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password(raw_password, self.password_hash)
