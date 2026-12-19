import pytest

from auth import hash_password, verify_password
from crud import get_user_by_email


USER_DATA = {
    "name": "Asha Rao",
    "email": "asha@example.com",
    "password": "Support@123"
}


def register_user(client):
    return client.post(
        "/register",
        json=USER_DATA
    )


def login_user(client):
    return client.post(
        "/login",
        json={
            "email": USER_DATA["email"],
            "password": USER_DATA["password"]
        }
    )


def test_password_hashing():
    hashed = hash_password("Support@123")

    assert hashed != "Support@123"
    assert verify_password("Support@123", hashed)
    assert not verify_password("WrongPassword", hashed)


def test_unique_password_salts():
    first = hash_password("Support@123")
    second = hash_password("Support@123")

    assert first != second


def test_registration(client, db_session):
    response = register_user(client)

    assert response.status_code == 201

    data = response.json()

    assert data["role"] == "user"
    assert data["email"] == USER_DATA["email"]
    assert "password" not in data

    user = get_user_by_email(
        db_session,
        USER_DATA["email"]
    )

    assert user is not None
    assert user.password != USER_DATA["password"]
    assert verify_password(
        USER_DATA["password"],
        user.password
    )


def test_duplicate_registration(client):
    assert register_user(client).status_code == 201

    response = register_user(client)

    assert response.status_code == 409


@pytest.mark.parametrize(
    "changes",
    [
        {"email": "invalid-email"},
        {"name": ""},
        {"name": "   "},
        {"password": "123"},
        {"role": "admin"}
    ]
)
def test_invalid_registration(client, changes):
    response = client.post(
        "/register",
        json={**USER_DATA, **changes}
    )

    assert response.status_code == 422


def test_missing_registration_field(client):
    response = client.post(
        "/register",
        json={
            "email": USER_DATA["email"],
            "password": USER_DATA["password"]
        }
    )

    assert response.status_code == 422


def test_successful_login(client):
    register_user(client)

    response = login_user(client)

    assert response.status_code == 200
    assert response.json()["user"]["role"] == "user"
    assert "support_session" in client.cookies


def test_incorrect_password(client):
    register_user(client)

    response = client.post(
        "/login",
        json={
            "email": USER_DATA["email"],
            "password": "WrongPassword"
        }
    )

    assert response.status_code == 401


def test_unknown_email(client):
    response = client.post(
        "/login",
        json={
            "email": "unknown@example.com",
            "password": "Support@123"
        }
    )

    assert response.status_code == 401


def test_inactive_user(client, db_session):
    register_user(client)

    user = get_user_by_email(
        db_session,
        USER_DATA["email"]
    )

    user.is_active = False
    db_session.commit()

    assert login_user(client).status_code == 401


def test_unauthenticated_access(client):
    response = client.get("/me")

    assert response.status_code == 401


def test_authenticated_access(client):
    register_user(client)
    login_user(client)

    response = client.get("/me")

    assert response.status_code == 200
    assert response.json()["email"] == USER_DATA["email"]


def test_logout(client):
    register_user(client)
    login_user(client)

    response = client.post("/logout")

    assert response.status_code == 200
    assert "support_session" not in client.cookies
    assert client.get("/me").status_code == 401


def test_logout_without_login(client):
    response = client.post("/logout")

    assert response.status_code == 401


def test_tampered_session_cookie(client):
    register_user(client)
    login_user(client)

    cookie = client.cookies.get("support_session")

    client.cookies.clear()

    client.cookies.set(
        "support_session",
        cookie + "tampered"
    )

    assert client.get("/me").status_code == 401