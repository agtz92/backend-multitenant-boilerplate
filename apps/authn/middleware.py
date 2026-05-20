"""HTTP middleware that pre-parses the bearer token.

We only stash the verified ``AuthenticatedUser`` on ``request.auth_user``;
the GraphQL context layer is responsible for loading the corresponding
``users.User`` row, resolving the active tenant, and validating membership.
"""
from __future__ import annotations

from typing import Callable

from django.http import HttpRequest, HttpResponse

from apps.authn.providers import get_auth_provider
from apps.authn.providers.base import AuthError, AuthenticatedUser


class JWTAuthenticationMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        request.auth_user = self._extract(request)  # type: ignore[attr-defined]
        return self.get_response(request)

    @staticmethod
    def _extract(request: HttpRequest) -> AuthenticatedUser | None:
        header = request.headers.get("Authorization", "")
        if not header.lower().startswith("bearer "):
            return None
        token = header.split(" ", 1)[1].strip()
        if not token:
            return None
        try:
            return get_auth_provider().verify_token(token)
        except AuthError:
            return None
