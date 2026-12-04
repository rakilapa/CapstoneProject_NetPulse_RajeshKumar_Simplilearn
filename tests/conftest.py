import pytest

from app.auth import get_current_user
from app.database import UserORM
from app.main import app


@pytest.fixture(autouse=True)
def legacy_api_tests_use_admin_role(request):
    if request.node.get_closest_marker("real_auth"):
        yield
        return

    test_admin = UserORM(
        id="legacy-test-admin",
        username="test-admin",
        hashed_password="not-used",
        role="admin",
        is_active=True,
    )
    app.dependency_overrides[get_current_user] = lambda: test_admin
    try:
        yield
    finally:
        app.dependency_overrides.pop(get_current_user, None)
