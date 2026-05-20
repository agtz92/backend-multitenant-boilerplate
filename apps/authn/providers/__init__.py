"""Auth provider strategy.

Two implementations are wired through ``get_auth_provider()``:

* ``LocalAuthProvider``  — HS256 JWT signed with a local secret; password
  stored in ``LocalCredential``. Used in development.
* ``SupabaseAuthProvider`` — RS256 JWT issued by Supabase Auth, verified via
  its JWKS endpoint; signups/logins are delegated to Supabase. Used in
  production.

The provider exposes a small surface: ``signup``, ``login``, ``logout``,
``request_password_reset``, ``verify_token``. Code outside this package
should depend only on the ``AuthProvider`` protocol below.
"""
from __future__ import annotations

from functools import lru_cache

from config.app_settings import get_settings

from .base import AuthProvider, AuthResult, AuthenticatedUser
from .local import LocalAuthProvider
from .supabase import SupabaseAuthProvider


@lru_cache(maxsize=1)
def get_auth_provider() -> AuthProvider:
    settings = get_settings()
    if settings.auth_provider == "supabase":
        return SupabaseAuthProvider(settings)
    return LocalAuthProvider(settings)


__all__ = [
    "AuthProvider",
    "AuthResult",
    "AuthenticatedUser",
    "LocalAuthProvider",
    "SupabaseAuthProvider",
    "get_auth_provider",
]
