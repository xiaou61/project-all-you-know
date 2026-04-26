from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings


PREFIX = "fernet:"


def encrypt_secret(value: str) -> str:
    return f"{PREFIX}{_fernet().encrypt(value.encode('utf-8')).decode('utf-8')}"


def decrypt_secret(value: str | None) -> str | None:
    if not value:
        return None
    token = value.removeprefix(PREFIX)
    try:
        return _fernet().decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return None


def mask_secret(value: str | None) -> str | None:
    if not value:
        return None
    stripped = value.strip()
    if len(stripped) <= 10:
        return "******"
    return f"{stripped[:6]}...{stripped[-4:]}"


def _fernet() -> Fernet:
    settings = get_settings()
    secret = settings.ai_credential_secret or settings.jwt_secret
    digest = hashlib.sha256(secret.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))

