"""Auth provider protocol and shared dataclasses."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class AuthError(Exception):
    """Raised when authentication / token verification fails."""


@dataclass(frozen=True, slots=True)
class AuthenticatedUser:
    """Identity extracted from a verified token."""

    id: str  # UUID string — matches users.User.id
    email: str
    full_name: str = ""


@dataclass(frozen=True, slots=True)
class AuthResult:
    """Returned by signup / login."""

    access_token: str
    refresh_token: str | None
    user: AuthenticatedUser


class AuthProvider(Protocol):
    """Strategy interface implemented by ``LocalAuthProvider`` and ``SupabaseAuthProvider``."""

    def signup(self, *, email: str, password: str, full_name: str = "") -> AuthResult: ...

    def login(self, *, email: str, password: str) -> AuthResult: ...

    def logout(self, *, access_token: str) -> None: ...

    def request_password_reset(self, *, email: str) -> None: ...

    def verify_token(self, token: str) -> AuthenticatedUser: ...
