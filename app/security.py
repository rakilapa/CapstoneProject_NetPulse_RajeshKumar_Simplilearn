"""Password hashing and signed access-token helpers."""

from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash
from pwdlib.exceptions import PwdlibError

from app.config import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    JWT_ALGORITHM,
    JWT_SECRET_KEY,
)

password_hash = PasswordHash.recommended()
_dummy_password_hash = password_hash.hash("not-a-real-netpulse-account-password")


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        return password_hash.verify(password, hashed_password)
    except PwdlibError:
        password_hash.verify(password, _dummy_password_hash)
        return False


def create_access_token(username: str) -> tuple[str, int]:
    now = datetime.now(timezone.utc)
    expires_in = ACCESS_TOKEN_EXPIRE_MINUTES * 60
    token = jwt.encode(
        {
            "sub": username,
            "iat": now,
            "exp": now + timedelta(seconds=expires_in),
        },
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )
    return token, expires_in


def decode_access_token(token: str) -> str:
    claims = jwt.decode(
        token,
        JWT_SECRET_KEY,
        algorithms=[JWT_ALGORITHM],
        options={"require": ["sub", "iat", "exp"]},
    )
    username = claims.get("sub")
    if not isinstance(username, str) or not username:
        raise jwt.InvalidTokenError("Invalid subject")
    return username
