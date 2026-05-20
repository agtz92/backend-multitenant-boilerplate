"""Local mock auth provider.

Signs HS256 tokens with a secret from the environment. Persists credentials
in the ``LocalCredential`` table; never call this in production.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from django.db import transaction

from config.app_settings import AppSettings

from .base import AuthenticatedUser, AuthError, AuthProvider, AuthResult


class LocalAuthProvider(AuthProvider):
    def __init__(self, settings: AppSettings) -> None:
        self._secret = settings.local_jwt_secret
        self._algorithm = settings.local_jwt_algorithm
        self._expiry_minutes = settings.local_jwt_expiry_minutes

    # ---- public API ------------------------------------------------------
    def signup(self, *, email: str, password: str, full_name: str = "") -> AuthResult:
        from apps.authn.models import LocalCredential
        from apps.users.models import User

        email = email.strip().lower()
        if not email or not password:
            raise AuthError("Email and password are required.")
        if User.objects.filter(email=email).exists():
            raise AuthError("A user with that email already exists.")

        with transaction.atomic():
            user = User.objects.create(
                id=uuid.uuid4(),
                email=email,
                full_name=full_name,
            )
            credential = LocalCredential(user=user)
            credential.set_password(password)
            credential.save()

        return self._issue_token(user)

    def login(self, *, email: str, password: str) -> AuthResult:
        from apps.authn.models import LocalCredential

        email = email.strip().lower()
        try:
            credential = LocalCredential.objects.select_related("user").get(
                user__email=email
            )
        except LocalCredential.DoesNotExist as exc:
            raise AuthError("Invalid email or password.") from exc

        if not credential.check_password(password):
            raise AuthError("Invalid email or password.")

        return self._issue_token(credential.user)

    def logout(self, *, access_token: str) -> None:
        # Stateless JWT — no server-side revocation in the mock provider.
        return None

    def request_password_reset(self, *, email: str) -> None:
        # The mock provider does not send emails; this is a no-op so the
        # frontend flow can be exercised end-to-end in local dev.
        return None

    def verify_token(self, token: str) -> AuthenticatedUser:
        try:
            payload: dict[str, Any] = jwt.decode(
                token,
                self._secret,
                algorithms=[self._algorithm],
                options={"require": ["exp", "sub"]},
            )
        except jwt.InvalidTokenError as exc:
            raise AuthError(f"Invalid token: {exc}") from exc

        return AuthenticatedUser(
            id=str(payload["sub"]),
            email=payload.get("email", ""),
            full_name=payload.get("full_name", ""),
        )

    # ---- internals -------------------------------------------------------
    def _issue_token(self, user: Any) -> AuthResult:
        now = datetime.now(timezone.utc)
        payload = {
            "sub": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=self._expiry_minutes)).timestamp()),
        }
        token = jwt.encode(payload, self._secret, algorithm=self._algorithm)
        return AuthResult(
            access_token=token,
            refresh_token=None,
            user=AuthenticatedUser(
                id=str(user.id),
                email=user.email,
                full_name=user.full_name,
            ),
        )
