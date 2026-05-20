"""Tenant model."""
from __future__ import annotations

import re
import uuid

from django.core.exceptions import ValidationError
from django.db import models


SLUG_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{1,38}[a-z0-9])?$")


def _validate_slug(value: str) -> None:
    if not SLUG_RE.match(value):
        raise ValidationError(
            "Slug must be lowercase, 2-40 chars, alphanumeric and dashes, "
            "and must not start/end with a dash."
        )


class Tenant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    slug = models.SlugField(max_length=40, unique=True, validators=[_validate_slug])
    name = models.CharField(max_length=120)
    settings = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "tenants"
        ordering = ("name",)

    def __str__(self) -> str:
        return f"{self.name} ({self.slug})"
