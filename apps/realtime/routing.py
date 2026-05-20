"""WebSocket routes for GraphQL subscriptions.

Only mounted when ``ENABLE_REALTIME=true`` (see ``config.asgi``).
"""
from __future__ import annotations

from django.urls import path
from strawberry.channels import GraphQLWSConsumer

from graphql_api.schema import schema


websocket_urlpatterns = [
    path("graphql/", GraphQLWSConsumer.as_asgi(schema=schema)),
]
