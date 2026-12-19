import logging
from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import SQLAlchemyError

from auth import get_current_user
from database import get_db
from main import app
from models import User, SupportTicket


@pytest.fixture
def mock_db(client):

    database = MagicMock()

    def override_get_db():
        yield database

    app.dependency_overrides[get_db] = override_get_db

    return database


@pytest.fixture
def mock_authenticated_user(mock_db):

    user = User(
        id=1,
        name="Mock User",
        email="mock@example.com",
        role="user",
        is_active=True
    )

    app.dependency_overrides[get_current_user] = (
        lambda: user
    )

    return user


@pytest.fixture
def mock_ticket():

    now = datetime.now(timezone.utc).replace(
        tzinfo=None
    )

    return SupportTicket(
        id=10,
        title="Mock ticket",
        description="Mock ticket description",
        category="Technical",
        priority="Medium",
        status="Open",
        user_id=1,
        created_at=now,
        updated_at=now
    )


# Mandatory MagicMock scenario 1:
# Successful GET operation

def test_mock_get_ticket_success(
    client,
    mock_db,
    mock_authenticated_user,
    mock_ticket
):
    mock_db.get.return_value = mock_ticket

    response = client.get("/tickets/10")

    assert response.status_code == 200
    assert response.json()["id"] == 10
    assert response.json()["title"] == "Mock ticket"

    mock_db.get.assert_called_once_with(
        SupportTicket,
        10
    )


# Mandatory MagicMock scenario 2:
# Ticket not found

def test_mock_get_ticket_not_found(
    client,
    mock_db,
    mock_authenticated_user
):
    mock_db.get.return_value = None

    response = client.get("/tickets/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Ticket not found"

    mock_db.get.assert_called_once_with(
        SupportTicket,
        999
    )


# Mandatory MagicMock scenario 3:
# Successful POST operation

def test_mock_create_ticket_success(
    client,
    mock_db,
    mock_authenticated_user,
    ticket_data
):
    def simulate_refresh(ticket):

        now = datetime.now(timezone.utc).replace(
            tzinfo=None
        )

        ticket.id = 10
        ticket.created_at = now
        ticket.updated_at = now

    mock_db.refresh.side_effect = simulate_refresh

    response = client.post(
        "/tickets",
        json=ticket_data
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"] == 10
    assert data["user_id"] == 1
    assert data["status"] == "Open"

    mock_db.add.assert_called_once()
    mock_db.commit.assert_called_once()
    mock_db.refresh.assert_called_once()
    mock_db.rollback.assert_not_called()

    added_ticket = mock_db.add.call_args.args[0]

    assert isinstance(added_ticket, SupportTicket)
    assert added_ticket.user_id == 1


# Mandatory MagicMock scenario 4:
# Dependency exception and logging

def test_mock_dependency_exception(
    client,
    mock_db,
    mock_authenticated_user,
    caplog
):
    mock_db.get.side_effect = RuntimeError(
        "Sensitive internal exception details"
    )

    with caplog.at_level(
        logging.ERROR,
        logger="support_ticket"
    ):
        response = client.get("/tickets/10")

    assert response.status_code == 500

    assert response.json() == {
        "detail": "An unexpected error occurred"
    }

    assert "UNEXPECTED ERROR" in caplog.text
    assert "RuntimeError" in caplog.text

    assert (
        "Sensitive internal exception details"
        not in response.text
    )

    assert (
        "Sensitive internal exception details"
        not in caplog.text
    )

    mock_db.get.assert_called_once()


# Additional MagicMock authorization test

def test_mock_cross_user_access(
    client,
    mock_db,
    mock_authenticated_user,
    mock_ticket
):
    mock_ticket.user_id = 99

    mock_db.get.return_value = mock_ticket

    response = client.delete("/tickets/10")

    assert response.status_code == 403

    mock_db.delete.assert_not_called()
    mock_db.commit.assert_not_called()


# Additional MagicMock transaction test

def test_mock_failed_commit_rolls_back(
    client,
    mock_db,
    mock_authenticated_user,
    ticket_data
):
    mock_db.commit.side_effect = SQLAlchemyError(
        "Simulated commit failure"
    )

    response = client.post(
        "/tickets",
        json=ticket_data
    )

    assert response.status_code == 500

    mock_db.commit.assert_called_once()
    mock_db.rollback.assert_called_once()
    mock_db.refresh.assert_not_called()