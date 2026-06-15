import pytest
from fastapi import status


def test_register_user(client):
    """Test user registration."""
    response = client.post(
        "/api/auth/register",
        json={"email": "newuser@example.com", "password": "securepass123"},
    )
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["email"] == "newuser@example.com"
    assert data["role"] == "PARTICIPANT"


def test_register_duplicate_email(client):
    """Test registration with duplicate email."""
    client.post(
        "/api/auth/register",
        json={"email": "test@example.com", "password": "securepass123"},
    )
    response = client.post(
        "/api/auth/register",
        json={"email": "test@example.com", "password": "anotherpass123"},
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "already registered" in response.json()["detail"]


def test_register_weak_password(client):
    """Test registration with weak password."""
    response = client.post(
        "/api/auth/register",
        json={"email": "test@example.com", "password": "short"},
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


def test_login_success(client):
    """Test successful login."""
    # Register first
    client.post(
        "/api/auth/register",
        json={"email": "testlogin@example.com", "password": "securepass123"},
    )
    # Login
    response = client.post(
        "/api/auth/login",
        json={"email": "testlogin@example.com", "password": "securepass123"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password(client):
    """Test login with wrong password."""
    client.post(
        "/api/auth/register",
        json={"email": "testlogin@example.com", "password": "securepass123"},
    )
    response = client.post(
        "/api/auth/login",
        json={"email": "testlogin@example.com", "password": "wrongpass"},
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_login_nonexistent_user(client):
    """Test login with nonexistent user."""
    response = client.post(
        "/api/auth/login",
        json={"email": "nonexistent@example.com", "password": "password123"},
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
