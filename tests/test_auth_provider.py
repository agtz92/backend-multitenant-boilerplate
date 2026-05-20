"""LocalAuthProvider unit tests."""
from __future__ import annotations

import pytest

from apps.authn.providers import get_auth_provider
from apps.authn.providers.base import AuthError


@pytest.mark.django_db
def test_signup_creates_user_and_token() -> None:
    provider = get_auth_provider()
    result = provider.signup(email="alice@example.com", password="hunter2", full_name="Alice")

    assert result.access_token
    assert result.user.email == "alice@example.com"
    assert result.user.full_name == "Alice"


@pytest.mark.django_db
def test_login_with_wrong_password_fails() -> None:
    provider = get_auth_provider()
    provider.signup(email="bob@example.com", password="correct")

    with pytest.raises(AuthError):
        provider.login(email="bob@example.com", password="wrong")


@pytest.mark.django_db
def test_verify_token_roundtrip() -> None:
    provider = get_auth_provider()
    result = provider.signup(email="carol@example.com", password="hunter2")

    identity = provider.verify_token(result.access_token)

    assert identity.id == result.user.id
    assert identity.email == "carol@example.com"
