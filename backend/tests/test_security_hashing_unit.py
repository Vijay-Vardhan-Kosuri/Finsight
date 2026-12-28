"""Unit tests for bcrypt password hashing and JWT token helpers."""

from app.core.security import (
    create_access_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_bcrypt_hash_and_verify():
    hashed = hash_password("MySecretPass123!")
    assert hashed != "MySecretPass123!"
    assert verify_password("MySecretPass123!", hashed) is True
    assert verify_password("WrongPass", hashed) is False


def test_jwt_create_and_decode():
    token = create_access_token("user-123", {"roles": ["standard_user"]})
    payload = decode_token(token, expected_type="access")
    assert payload["sub"] == "user-123"
    assert payload["roles"] == ["standard_user"]
