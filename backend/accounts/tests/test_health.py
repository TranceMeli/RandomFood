import pytest
from rest_framework.test import APIClient

from accounts.models import User, UserRole


def test_health_endpoint_is_public():
    response = APIClient().get("/api/v1/health/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.django_db
def test_new_user_defaults_to_customer_role():
    user = User.objects.create_user("anna", "anna@example.com", "s3cret-pass-123")
    assert user.role == UserRole.CUSTOMER
