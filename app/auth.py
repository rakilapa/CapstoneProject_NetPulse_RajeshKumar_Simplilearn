"""Authentication and role-based authorization dependencies."""

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import UserORM, get_db
from app.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> UserORM:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized()
    try:
        username = decode_access_token(credentials.credentials)
    except jwt.InvalidTokenError:
        raise unauthorized() from None

    user = db.query(UserORM).filter(UserORM.username == username).first()
    if user is None or not user.is_active:
        raise unauthorized()
    return user


def require_admin(user: UserORM = Depends(get_current_user)) -> UserORM:
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator role required",
        )
    return user
