import pytest
from fastapi import status


def test_create_quiz(client):
    """Test quiz creation by admin."""
    # Register admin
    client.post(
        "/api/auth/register",
        json={"email": "admin@example.com", "password": "adminpass123"},
    )
    # Login
    login_response = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "adminpass123"},
    )
    token = login_response.json()["access_token"]

    # Create quiz
    response = client.post(
        "/api/admin/quizzes",
        json={"title": "My Quiz", "description": "A test quiz", "active": True},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["title"] == "My Quiz"
    assert data["active"] is True


def test_list_quizzes(client):
    """Test listing quizzes."""
    response = client.get("/api/quizzes")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)


def test_get_quiz_detail(client):
    """Test getting quiz detail."""
    # Register and login as admin
    client.post(
        "/api/auth/register",
        json={"email": "admin@example.com", "password": "adminpass123"},
    )
    login_response = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "adminpass123"},
    )
    token = login_response.json()["access_token"]

    # Create quiz
    create_response = client.post(
        "/api/admin/quizzes",
        json={"title": "My Quiz", "description": "A test quiz", "active": True},
        headers={"Authorization": f"Bearer {token}"},
    )
    quiz_id = create_response.json()["id"]

    # Get quiz detail
    response = client.get(f"/api/quizzes/{quiz_id}")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["id"] == quiz_id
    assert data["title"] == "My Quiz"


def test_start_quiz(client):
    """Test starting a quiz session."""
    # Register and login
    client.post(
        "/api/auth/register",
        json={"email": "user@example.com", "password": "userpass123"},
    )
    login_response = client.post(
        "/api/auth/login",
        json={"email": "user@example.com", "password": "userpass123"},
    )
    user_token = login_response.json()["access_token"]

    # Admin creates quiz
    client.post(
        "/api/auth/register",
        json={"email": "admin@example.com", "password": "adminpass123"},
    )
    admin_login = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "adminpass123"},
    )
    admin_token = admin_login.json()["access_token"]

    create_response = client.post(
        "/api/admin/quizzes",
        json={"title": "My Quiz", "description": "A test quiz", "active": True},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    quiz_id = create_response.json()["id"]

    # Start quiz
    response = client.post(
        f"/api/quiz/start/{quiz_id}",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert response.status_code in [status.HTTP_201_CREATED, status.HTTP_200_OK]
    data = response.json()
    assert "id" in data  # Session ID
