from __future__ import annotations

import time
from datetime import timedelta

import pytest
from jose import jwt, JWTError

from app.services.auth_service import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


class TestPasswordHashing:
    def test_hash_is_not_plain(self):
        plain = "MySecurePass123!"
        hashed = hash_password(plain)
        assert hashed != plain

    def test_hash_is_bcrypt(self):
        hashed = hash_password("password")
        assert hashed.startswith("$2b$")

    def test_same_password_different_hashes(self):
        pw = "SamePassword"
        h1 = hash_password(pw)
        h2 = hash_password(pw)
        assert h1 != h2

    def test_verify_correct_password(self):
        plain = "CorrectHorseBatteryStaple"
        hashed = hash_password(plain)
        assert verify_password(plain, hashed) is True

    def test_verify_wrong_password(self):
        hashed = hash_password("correct")
        assert verify_password("wrong", hashed) is False

    def test_verify_empty_password(self):
        hashed = hash_password("notempty")
        assert verify_password("", hashed) is False


class TestJWTToken:
    def test_create_token_returns_string(self):
        token = create_access_token("user@test.com", ["items:read"])
        assert isinstance(token, str)
        assert len(token) > 20

    def test_decode_token_contains_sub(self):
        token = create_access_token("alice@test.com", ["items:read", "orders:read"])
        payload = decode_access_token(token)
        assert payload["sub"] == "alice@test.com"

    def test_decode_token_contains_permissions(self):
        perms = ["items:read", "orders:write", "analytics:read"]
        token = create_access_token("user@test.com", perms)
        payload = decode_access_token(token)
        assert payload["permissions"] == perms

    def test_decode_token_contains_exp(self):
        token = create_access_token("user@test.com", [])
        payload = decode_access_token(token)
        assert "exp" in payload

    def test_custom_expiry(self):
        token = create_access_token("user@test.com", [], expires_delta=timedelta(seconds=2))
        payload = decode_access_token(token)
        assert payload["exp"] > time.time()
        assert payload["exp"] < time.time() + 10

    def test_expired_token_raises(self):
        token = create_access_token("user@test.com", [], expires_delta=timedelta(seconds=-1))
        with pytest.raises(JWTError):
            decode_access_token(token)

    def test_tampered_token_raises(self):
        token = create_access_token("user@test.com", ["items:read"])
        tampered = token[:-5] + "XXXXX"
        with pytest.raises(JWTError):
            decode_access_token(tampered)

    def test_empty_permissions_list(self):
        token = create_access_token("user@test.com", [])
        payload = decode_access_token(token)
        assert payload["permissions"] == []
