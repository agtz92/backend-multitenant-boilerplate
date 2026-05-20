"""Root URL configuration."""
from __future__ import annotations

from django.http import JsonResponse
from django.urls import path

from graphql_api.schema import GraphQLView, schema


def healthcheck(_request) -> JsonResponse:  # type: ignore[no-untyped-def]
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("health/", healthcheck, name="health"),
    path(
        "graphql/",
        GraphQLView.as_view(schema=schema, graphql_ide="graphiql"),
        name="graphql",
    ),
]
