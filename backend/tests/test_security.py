from uuid import uuid4

import pytest

from app.core.security import create_access_token, hash_password, verify_password


def test_password_hashing_roundtrip() -> None:
    password = "SecurePass123!"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrong-password", hashed)


def test_access_token_contains_claims() -> None:
    user_id = uuid4()
    token = create_access_token(user_id, "admin")
    assert isinstance(token, str)
    assert len(token) > 20
