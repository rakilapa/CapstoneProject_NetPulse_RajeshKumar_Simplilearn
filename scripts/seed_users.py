"""Create the local NetPulse demo administrator and viewer without overwriting users."""

import os

from sqlalchemy.orm import sessionmaker

from app.database import SessionLocal, UserORM, init_db
from app.security import hash_password

DEMO_USERS = (("admin", "admin"), ("viewer", "viewer"))
MINIMUM_PASSWORD_LENGTH = 12


def seed_users(session_factory: sessionmaker | None = None) -> tuple[int, int]:
    """Create missing demo accounts; return created and existing counts."""
    passwords = {
        "admin": os.getenv("DEMO_ADMIN_PASSWORD", ""),
        "viewer": os.getenv("DEMO_VIEWER_PASSWORD", ""),
    }
    missing = [
        f"DEMO_{role.upper()}_PASSWORD"
        for role, value in passwords.items()
        if not value or value.startswith("replace_with_")
    ]
    if missing:
        raise RuntimeError(
            "Set " + " and ".join(missing) + " in the local .env before seeding."
        )
    if any(len(value) < MINIMUM_PASSWORD_LENGTH for value in passwords.values()):
        raise RuntimeError(
            f"Demo passwords must each be at least {MINIMUM_PASSWORD_LENGTH} characters."
        )
    if session_factory is None:
        init_db()
        session_factory = SessionLocal

    created = 0
    existing = 0
    with session_factory() as db:
        for username, role in DEMO_USERS:
            user = db.query(UserORM).filter(UserORM.username == username).first()
            if user is not None:
                existing += 1
                continue
            db.add(
                UserORM(
                    username=username,
                    hashed_password=hash_password(passwords[role]),
                    role=role,
                    is_active=True,
                )
            )
            created += 1
        db.commit()
        total = db.query(UserORM).count()

    print(
        f"Demo user seed complete: {created} created, {existing} already existed, "
        f"{total} total users."
    )
    return created, existing


def main() -> None:
    try:
        seed_users()
    except RuntimeError as exc:
        raise SystemExit(str(exc)) from None


if __name__ == "__main__":
    main()
