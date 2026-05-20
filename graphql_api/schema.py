"""Root Strawberry schema + Django integration."""
from __future__ import annotations

from typing import Any

import strawberry
from django.http import HttpRequest

try:
    # strawberry-graphql-django >= 0.40
    from strawberry_django.views import AsyncGraphQLView
except ImportError:  # pragma: no cover — older alias
    from strawberry.django.views import AsyncGraphQLView  # type: ignore[no-redef]

from config.app_settings import get_settings

from .context import build_context
from .mutations import Mutation
from .queries import Query
from .subscriptions import Subscription


def _build_schema() -> strawberry.Schema:
    if get_settings().enable_realtime:
        return strawberry.Schema(query=Query, mutation=Mutation, subscription=Subscription)
    return strawberry.Schema(query=Query, mutation=Mutation)


schema = _build_schema()


class GraphQLView(AsyncGraphQLView):
    """Async GraphQL view wired to our async context builder.

    The ``schema`` is passed via ``as_view(schema=...)`` in ``config.urls``;
    this subclass exists only to inject the async tenant-aware context.
    """

    async def get_context(self, request: HttpRequest, response: Any = None) -> Any:  # noqa: ARG002
        return await build_context(request)
