"""Supabase auth provider.

Auth is delegated to Supabase Auth (REST + JWKS):

* ``signup`` / ``login`` / ``request_password_reset`` hit the Supabase REST
  endpoints with the public anon key.
* ``verify_token`` validates RS256 JWTs against the public JWKS document
  published by Supabase. JWKS are cached in process memory.

The first time a user authenticates, a corresponding row in ``users.User`` is
created (using the JWT ``sub`` claim as the primary key) so foreign keys
inside this service stay consistent.
"""
from __future__ import annotations

import time
from typing import Any
from urllib.parse import urljoin

import jwt
import requests
from jwt import PyJWKClient

from config.app_settings import AppSettings

from .base import AuthenticatedUser, AuthError, AuthProvider, AuthResult


_JWKS_CACHE_TTL_SECONDS = 3600


class SupabaseAuthProvider(AuthProvider):
    def __init__(self, settings: AppSettings) -> None:
        if not settings.supabase_url or not settings.supabase_anon_key:
            raise RuntimeError(
                "SUPABASE_URL and SUPABASE_ANON_KEY must be set when "
                "AUTH_PROVIDER=supabase."
            )
        self._url = settings.supabase_url.rstrip("/")
        self._anon_key = settings.supabase_anon_key
        self._audience = settings.supabase_jwt_audience
        self._jwks_client: PyJWKClient | None = None
        self._jwks_fetched_at: float = 0.0

    # ---- public API ------------------------------------------------------
    def signup(self, *, email: str, password: str, full_name: str = "") -> AuthResult:
        body: dict[str, Any] = {"email": email, "password": password}
        if full_name:
            body["data"] = {"full_name": full_name}
        data = self._post("/auth/v1/signup", body)
        return self._auth_result_from_payload(data)

    def login(self, *, email: str, password: str) -> AuthResult:
        data = self._post(
            "/auth/v1/token?grant_type=password",
            {"email": email, "password": password},
        )
        return self._auth_result_from_payload(data)

    def logout(self, *, access_token: str) -> None:
        self._post("/auth/v1/logout", {}, bearer=access_token)

    def request_password_reset(self, *, email: str) -> None:
        self._post("/auth/v1/recover", {"email": email})

    def verify_token(self, token: str) -> AuthenticatedUser:
        try:
            signing_key = self._get_jwks_client().get_signing_key_from_jwt(token).key
            payload: dict[str, Any] = jwt.decode(
                token,
                signing_key,
                algorithms=["RS256"],
                audience=self._audience,
                options={"require": ["exp", "sub"]},
            )
        except jwt.InvalidTokenError as exc:
            raise AuthError(f"Invalid Supabase token: {exc}") from exc

        return AuthenticatedUser(
            id=str(payload["sub"]),
            email=payload.get("email", ""),
            full_name=(payload.get("user_metadata") or {}).get("full_name", ""),
        )

    # ---- internals -------------------------------------------------------
    def _get_jwks_client(self) -> PyJWKClient:
        if self._jwks_client is None or (
            time.time() - self._jwks_fetched_at > _JWKS_CACHE_TTL_SECONDS
        ):
            jwks_url = urljoin(self._url + "/", "auth/v1/.well-known/jwks.json")
            self._jwks_client = PyJWKClient(jwks_url, cache_keys=True)
            self._jwks_fetched_at = time.time()
        return self._jwks_client

    def _post(
        self,
        path: str,
        body: dict[str, Any],
        *,
        bearer: str | None = None,
    ) -> dict[str, Any]:
        headers = {
            "apikey": self._anon_key,
            "Content-Type": "application/json",
            "Authorization": f"Bearer {bearer or self._anon_key}",
        }
        try:
            response = requests.post(
                urljoin(self._url + "/", path.lstrip("/")),
                json=body,
                headers=headers,
                timeout=15,
            )
        except requests.RequestException as exc:
            raise AuthError(f"Could not reach Supabase: {exc}") from exc

        if response.status_code >= 400:
            try:
                detail = response.json()
            except Exception:  # noqa: BLE001
                detail = response.text
            raise AuthError(f"Supabase error ({response.status_code}): {detail}")
        return response.json() if response.content else {}

    def _auth_result_from_payload(self, data: dict[str, Any]) -> AuthResult:
        access_token = data.get("access_token")
        if not access_token:
            raise AuthError("Supabase did not return an access_token.")
        user_data = data.get("user") or {}
        return AuthResult(
            access_token=access_token,
            refresh_token=data.get("refresh_token"),
            user=AuthenticatedUser(
                id=str(user_data.get("id", "")),
                email=user_data.get("email", ""),
                full_name=(user_data.get("user_metadata") or {}).get("full_name", ""),
            ),
        )
