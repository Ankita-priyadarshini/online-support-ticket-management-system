import logging


def test_registration_logging(
    client,
    user_data,
    caplog
):
    with caplog.at_level(
        logging.INFO,
        logger="support_ticket"
    ):
        response = client.post(
            "/register",
            json=user_data
        )

    assert response.status_code == 201
    assert "USER REGISTERED" in caplog.text
    assert user_data["password"] not in caplog.text


def test_successful_login_logging(
    authenticated_client,
    caplog
):
    assert "LOGIN SUCCESS" in caplog.text or (
        any(
            "LOGIN SUCCESS" in record.message
            for record in caplog.get_records("setup")
        )
    )


def test_failed_login_logging(client, caplog):
    with caplog.at_level(
        logging.WARNING,
        logger="support_ticket"
    ):
        response = client.post(
            "/login",
            json={
                "email": "unknown@example.com",
                "password": "SensitivePassword123"
            }
        )

    assert response.status_code == 401
    assert "LOGIN FAILED" in caplog.text
    assert "SensitivePassword123" not in caplog.text


def test_unauthorized_access_logging(client, caplog):
    response = client.get("/dashboard")

    assert response.status_code == 401
    assert "HTTP ERROR" in caplog.text
    assert "status=401" in caplog.text


def test_forbidden_access_logging(
    authenticated_client,
    caplog
):
    response = authenticated_client.get(
        "/admin/dashboard"
    )

    assert response.status_code == 403
    assert "status=403" in caplog.text


def test_validation_error_logging(client, caplog):
    response = client.post(
        "/register",
        json={
            "name": "Test User",
            "email": "invalid-email",
            "password": "PrivatePassword123"
        }
    )

    assert response.status_code == 422
    assert "VALIDATION ERROR" in caplog.text
    assert "PrivatePassword123" not in caplog.text
    assert "PrivatePassword123" not in response.text


def test_not_found_logging(
    authenticated_client,
    caplog
):
    response = authenticated_client.get(
        "/tickets/999999"
    )

    assert response.status_code == 404
    assert "status=404" in caplog.text


def test_ticket_creation_logging(
    authenticated_client,
    ticket_data,
    caplog
):
    with caplog.at_level(
        logging.INFO,
        logger="support_ticket"
    ):
        response = authenticated_client.post(
            "/tickets",
            json=ticket_data
        )

    assert response.status_code == 201
    assert "TICKET CREATED" in caplog.text


def test_logout_logging(
    authenticated_client,
    caplog
):
    with caplog.at_level(
        logging.INFO,
        logger="support_ticket"
    ):
        response = authenticated_client.post(
            "/logout"
        )

    assert response.status_code == 200
    assert "LOGOUT SUCCESS" in caplog.text