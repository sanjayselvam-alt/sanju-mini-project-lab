from uuid import uuid4

import jwt

from app.config import settings
from app.security import create_access_token, hash_password, verify_password, decode_access_token


def test_password_hash_is_not_plaintext_and_verifies():
    password = "a-long-demo-password-2026"
    stored = hash_password(password)
    assert stored != password
    assert verify_password(password, stored)
    assert not verify_password("incorrect-password", stored)


def test_access_token_is_scoped_to_user_and_organization():
    user_id = uuid4()
    organization_id = uuid4()
    encoded = create_access_token(user_id, organization_id, "sales")
    claims = decode_access_token(encoded)
    assert claims["sub"] == str(user_id)
    assert claims["org"] == str(organization_id)
    assert claims["role"] == "sales"
    assert claims["iss"] == settings.jwt_issuer


def test_access_token_rejects_wrong_secret():
    encoded = create_access_token(uuid4(), uuid4(), "viewer")
    try:
        jwt.decode(encoded, "wrong-secret-that-is-at-least-32-characters", algorithms=["HS256"], issuer=settings.jwt_issuer)
    except jwt.InvalidSignatureError:
        return
    raise AssertionError("Token accepted a different signing secret")
