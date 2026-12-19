import pytest
from sqlalchemy.exc import IntegrityError

from models import SupportTicket, User


@pytest.mark.parametrize(
    "payload",
    [
        {"user_id": 999},
        {"status": "Resolved"},
        {"id": 999}
    ]
)
def test_ticket_mass_assignment(
    authenticated_client,
    created_ticket,
    payload
):
    response = authenticated_client.patch(
        f"/tickets/{created_ticket['id']}",
        json=payload
    )

    assert response.status_code == 422


def test_password_not_exposed_in_validation(client):

    response = client.post(
        "/register",
        json={
            "name": "Test User",
            "email": "test@example.com",
            "password": "abc123"
        }
    )

    assert response.status_code == 422
    assert "abc123" not in response.text


def test_deactivated_user_session(
    authenticated_client,
    db_session
):
    user_id = authenticated_client.get(
        "/me"
    ).json()["id"]

    user = db_session.get(User, user_id)

    user.is_active = False
    db_session.commit()

    response = authenticated_client.get("/tickets")

    assert response.status_code == 401


def test_changed_role_invalidates_session(
    authenticated_client,
    db_session
):
    user_id = authenticated_client.get(
        "/me"
    ).json()["id"]

    user = db_session.get(User, user_id)

    user.role = "admin"
    db_session.commit()

    response = authenticated_client.get(
        "/admin/dashboard"
    )

    assert response.status_code == 401


def test_duplicate_email_database_constraint(
    authenticated_client,
    db_session,
    user_data
):
    duplicate = User(
        name="Duplicate User",
        email=user_data["email"],
        password="synthetic-test-hash",
        role="user",
        is_active=True
    )

    db_session.add(duplicate)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()


def test_foreign_key_constraint(db_session):

    ticket = SupportTicket(
        title="Invalid owner",
        description="Foreign key test",
        category="Technical",
        priority="Low",
        status="Open",
        user_id=999999
    )

    db_session.add(ticket)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()


@pytest.mark.parametrize(
    "field,value",
    [
        ("category", "Invalid"),
        ("priority", "Urgent"),
        ("status", "Invalid")
    ]
)
def test_ticket_database_constraints(
    authenticated_client,
    db_session,
    field,
    value
):
    user_id = authenticated_client.get(
        "/me"
    ).json()["id"]

    ticket = SupportTicket(
        title="Constraint test",
        description="Database validation test",
        category="Technical",
        priority="Low",
        status="Open",
        user_id=user_id
    )

    setattr(ticket, field, value)

    db_session.add(ticket)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()


def test_invalid_role_database_constraint(db_session):

    user = User(
        name="Invalid Role",
        email="invalidrole@example.com",
        password="synthetic-test-hash",
        role="superadmin",
        is_active=True
    )

    db_session.add(user)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()