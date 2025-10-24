"""Integration tests for authentication endpoints."""
from fastapi import status


class TestUserRegistration:
    """Test user registration endpoint."""

    def test_register_new_user(self, client):
        """Test registering a new user."""
        user_data = {
            "email": "newuser@example.com",
            "password": "SecurePass123!",
        }
        response = client.post("/api/auth/register", json=user_data)

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["email"] == user_data["email"]
        assert "id" in data
        assert "hashed_password" not in data

    def test_register_duplicate_email(self, client, test_user):
        """Test registering with an already registered email."""
        user_data = {
            "email": test_user["email"],
            "password": "AnotherPass123!",
        }
        response = client.post("/api/auth/register", json=user_data)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "already registered" in response.json()["detail"].lower()

    def test_register_invalid_email(self, client):
        """Test registering with invalid email format."""
        user_data = {
            "email": "not-an-email",
            "password": "SecurePass123!",
        }
        response = client.post("/api/auth/register", json=user_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_register_weak_password(self, client):
        """Test registering with a weak password."""
        user_data = {
            "email": "user@example.com",
            "password": "weak",
        }
        response = client.post("/api/auth/register", json=user_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


class TestUserLogin:
    """Test user login endpoint."""

    def test_login_success(self, client, test_user, test_user_data):
        """Test successful login."""
        response = client.post(
            "/api/auth/login",
            data={
                "username": test_user_data["email"],
                "password": test_user_data["password"],
            },
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_login_wrong_password(self, client, test_user, test_user_data):
        """Test login with wrong password."""
        response = client.post(
            "/api/auth/login",
            data={
                "username": test_user_data["email"],
                "password": "WrongPassword123!",
            },
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_login_nonexistent_user(self, client):
        """Test login with non-existent user."""
        response = client.post(
            "/api/auth/login",
            data={
                "username": "nonexistent@example.com",
                "password": "SomePassword123!",
            },
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_login_missing_credentials(self, client):
        """Test login with missing credentials."""
        response = client.post("/api/auth/login", data={})

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


class TestPasswordReset:
    """Test password reset functionality."""

    def test_request_password_reset(self, client, test_user, test_user_data):
        """Test requesting a password reset."""
        response = client.post(
            "/api/auth/password-reset-request",
            json={"email": test_user_data["email"]},
        )

        assert response.status_code == status.HTTP_200_OK
        assert "reset link" in response.json()["message"].lower()

    def test_request_password_reset_nonexistent_email(self, client):
        """Test password reset request for non-existent email."""
        response = client.post(
            "/api/auth/password-reset-request",
            json={"email": "nonexistent@example.com"},
        )

        # Should return same message for security
        assert response.status_code == status.HTTP_200_OK
        assert "reset link" in response.json()["message"].lower()

    def test_reset_password_with_valid_token(self, client, test_user, test_user_data):
        """Test resetting password with a valid token."""
        from datetime import timedelta

        from app.core.security import create_access_token

        # Create a password reset token for the existing test user
        token = create_access_token(
            {"sub": test_user_data["email"], "type": "reset"},
            expires_delta=timedelta(hours=1),
        )

        response = client.post(
            "/api/auth/password-reset",
            json={
                "token": token,
                "new_password": "NewSecurePass123!",
            },
        )

        assert response.status_code == status.HTTP_200_OK

    def test_reset_password_with_invalid_token(self, client):
        """Test resetting password with invalid token."""
        response = client.post(
            "/api/auth/password-reset",
            json={
                "token": "invalid.token.here",
                "new_password": "NewSecurePass123!",
            },
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
