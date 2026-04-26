from datetime import timedelta

from app.core.security import create_access_token, decode_access_token, get_password_hash, verify_password


def test_password_hash_does_not_store_plain_text() -> None:
    password_hash = get_password_hash("strong-password")

    assert password_hash != "strong-password"
    assert verify_password("strong-password", password_hash)
    assert not verify_password("wrong-password", password_hash)


def test_access_token_round_trip() -> None:
    token = create_access_token("user-1", expires_delta=timedelta(minutes=5))

    assert decode_access_token(token) == "user-1"

