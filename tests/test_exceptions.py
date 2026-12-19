import logging
from unittest.mock import patch

from sqlalchemy.exc import SQLAlchemyError

from database import get_db
from main import app


# E01 - Database failure during ticket creation

def test_e01_database_failure_create(
    authenticated_client,
    db_session,
    ticket_data,
    caplog
):
    with patch.object(
        db_session,
        "commit",
        side_effect=SQLAlchemyError(
            "Simulated database write failure"
        )
    ):
        with caplog.at_level(
            logging.ERROR,
            logger="support_ticket"
        ):
            response = authenticated_client.post(
                "/tickets",
                json=ticket_data
            )

    assert response.status_code == 500

    assert response.json() == {
        "detail": "A database error occurred"
    }

    assert "DATABASE ERROR" in caplog.text
    assert "POST /tickets" in caplog.text

    # Verify failed transaction did not create a ticket
    response = authenticated_client.get("/tickets")

    assert response.status_code == 200
    assert response.json() == []


# E02 - Database failure during ticket retrieval

def test_e02_database_failure_retrieve(
    authenticated_client,
    created_ticket,
    caplog
):
    with patch(
        "crud.get_ticket_by_id",
        side_effect=SQLAlchemyError(
            "Simulated database read failure"
        )
    ):
        with caplog.at_level(
            logging.ERROR,
            logger="support_ticket"
        ):
            response = authenticated_client.get(
                f"/tickets/{created_ticket['id']}"
            )

    assert response.status_code == 500

    assert response.json() == {
        "detail": "A database error occurred"
    }

    assert "DATABASE ERROR" in caplog.text
    assert "GET /tickets/{ticket_id}" in caplog.text


# E03 - Unexpected exception during update

def test_e03_unexpected_update_failure(
    authenticated_client,
    created_ticket,
    caplog
):
    ticket_id = created_ticket["id"]

    with patch(
        "crud.update_ticket",
        side_effect=RuntimeError(
            "Simulated update failure"
        )
    ):
        with caplog.at_level(
            logging.ERROR,
            logger="support_ticket"
        ):
            response = authenticated_client.patch(
                f"/tickets/{ticket_id}",
                json={"priority": "High"}
            )

    assert response.status_code == 500

    assert response.json() == {
        "detail": "An unexpected error occurred"
    }

    assert "UNEXPECTED ERROR" in caplog.text
    assert "PATCH /tickets/{ticket_id}" in caplog.text

    # Original data remains unchanged
    response = authenticated_client.get(
        f"/tickets/{ticket_id}"
    )

    assert response.status_code == 200

    assert (
        response.json()["priority"]
        == created_ticket["priority"]
    )


# E04 - Unexpected exception during deletion

def test_e04_unexpected_delete_failure(
    authenticated_client,
    created_ticket,
    caplog
):
    ticket_id = created_ticket["id"]

    with patch(
        "crud.delete_ticket",
        side_effect=RuntimeError(
            "Simulated deletion failure"
        )
    ):
        with caplog.at_level(
            logging.ERROR,
            logger="support_ticket"
        ):
            response = authenticated_client.delete(
                f"/tickets/{ticket_id}"
            )

    assert response.status_code == 500

    assert response.json() == {
        "detail": "An unexpected error occurred"
    }

    assert "UNEXPECTED ERROR" in caplog.text
    assert "DELETE /tickets/{ticket_id}" in caplog.text

    # Verify ticket was not deleted
    response = authenticated_client.get(
        f"/tickets/{ticket_id}"
    )

    assert response.status_code == 200


# E06 - Database session/dependency failure

def test_e06_database_dependency_failure(
    authenticated_client,
    caplog
):
    def failing_dependency():
        raise SQLAlchemyError(
            "Simulated database connection failure"
        )

    original_override = (
        app.dependency_overrides[get_db]
    )

    app.dependency_overrides[get_db] = (
        failing_dependency
    )

    try:
        with caplog.at_level(
            logging.ERROR,
            logger="support_ticket"
        ):
            response = authenticated_client.get(
                "/tickets"
            )

        assert response.status_code == 500

        assert response.json() == {
            "detail": "A database error occurred"
        }

        assert "DATABASE ERROR" in caplog.text

    finally:
        app.dependency_overrides[get_db] = (
            original_override
        )