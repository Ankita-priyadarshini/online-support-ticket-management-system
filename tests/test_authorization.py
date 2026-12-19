import pytest


SECOND_USER = {
    "name": "Second User",
    "email": "second@example.com",
    "password": "Second@123"
}


def login_second_user(client):

    assert client.post("/logout").status_code == 200

    assert client.post(
        "/register",
        json=SECOND_USER
    ).status_code == 201

    assert client.post(
        "/login",
        json={
            "email": SECOND_USER["email"],
            "password": SECOND_USER["password"]
        }
    ).status_code == 200


@pytest.mark.parametrize(
    "method",
    ["GET", "PUT", "PATCH", "DELETE"]
)
def test_cross_user_ticket_access(
    authenticated_client,
    created_ticket,
    ticket_data,
    method
):
    login_second_user(authenticated_client)

    kwargs = {}

    if method == "PUT":
        kwargs["json"] = ticket_data

    elif method == "PATCH":
        kwargs["json"] = {"priority": "High"}

    response = authenticated_client.request(
        method,
        f"/tickets/{created_ticket['id']}",
        **kwargs
    )

    assert response.status_code == 403


def test_ticket_list_isolation(
    authenticated_client,
    created_ticket,
    ticket_data
):
    login_second_user(authenticated_client)

    response = authenticated_client.get("/tickets")

    assert response.status_code == 200
    assert response.json() == []

    second_ticket = authenticated_client.post(
        "/tickets",
        json=ticket_data
    )

    assert second_ticket.status_code == 201

    tickets = authenticated_client.get(
        "/tickets"
    ).json()

    assert len(tickets) == 1
    assert tickets[0]["id"] != created_ticket["id"]


def test_dashboard_isolation(
    authenticated_client,
    created_ticket
):
    login_second_user(authenticated_client)

    response = authenticated_client.get("/dashboard")

    assert response.status_code == 200
    assert response.json()["total_tickets"] == 0
    assert response.json()["recent_tickets"] == []


@pytest.mark.parametrize(
    "method,path",
    [
        ("GET", "/admin/dashboard"),
        ("GET", "/admin/users"),
        ("GET", "/admin/tickets"),
        ("PATCH", "/admin/tickets/1")
    ]
)
def test_user_cannot_access_admin(
    authenticated_client,
    method,
    path
):
    kwargs = {}

    if method == "PATCH":
        kwargs["json"] = {"status": "Resolved"}

    response = authenticated_client.request(
        method,
        path,
        **kwargs
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "method,path",
    [
        ("GET", "/admin/dashboard"),
        ("GET", "/admin/users"),
        ("GET", "/admin/tickets"),
        ("PATCH", "/admin/tickets/1")
    ]
)
def test_unauthenticated_admin_access(
    client,
    method,
    path
):
    kwargs = {}

    if method == "PATCH":
        kwargs["json"] = {"status": "Resolved"}

    response = client.request(
        method,
        path,
        **kwargs
    )

    assert response.status_code == 401


def test_admin_dashboard(admin_client):

    response = admin_client.get("/admin/dashboard")

    assert response.status_code == 200
    assert response.json()["total_users"] == 1
    assert response.json()["total_tickets"] == 0


def test_admin_list_users(admin_client):

    response = admin_client.get("/admin/users")

    assert response.status_code == 200
    assert len(response.json()) == 1

    for user in response.json():
        assert "password" not in user


def test_admin_cannot_create_ticket(
    admin_client,
    ticket_data
):
    response = admin_client.post(
        "/tickets",
        json=ticket_data
    )

    assert response.status_code == 403


def test_admin_cannot_access_user_dashboard(
    admin_client
):
    response = admin_client.get("/dashboard")

    assert response.status_code == 403


def test_admin_ticket_workflow(
    authenticated_client,
    created_ticket,
    admin_user
):
    client = authenticated_client
    ticket_id = created_ticket["id"]

    assert client.post("/logout").status_code == 200

    response = client.post(
        "/login",
        json={
            "email": admin_user.email,
            "password": "Admin@123"
        }
    )

    assert response.status_code == 200
    assert response.json()["user"]["role"] == "admin"

    # Retrieve all tickets with associated user details
    response = client.get("/admin/tickets")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["user"]["email"] == "asha@example.com"
    assert "password" not in response.json()[0]["user"]

    # Retrieve individual ticket
    response = client.get(f"/tickets/{ticket_id}")

    assert response.status_code == 200

    # Update ticket status
    response = client.patch(
        f"/admin/tickets/{ticket_id}",
        json={"status": "In Progress"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "In Progress"
    assert response.json()["priority"] == "Medium"

    # Update ticket priority
    response = client.patch(
        f"/admin/tickets/{ticket_id}",
        json={"priority": "High"}
    )

    assert response.status_code == 200
    assert response.json()["priority"] == "High"
    assert response.json()["status"] == "In Progress"

    # Verify dashboard statistics
    response = client.get("/admin/dashboard")

    assert response.status_code == 200
    assert response.json()["total_users"] == 2
    assert response.json()["total_tickets"] == 1
    assert response.json()["in_progress_tickets"] == 1

    # Delete ticket
    response = client.delete(f"/tickets/{ticket_id}")

    assert response.status_code == 200

    assert client.get(
        f"/tickets/{ticket_id}"
    ).status_code == 404

    # Verify statistics after deletion
    assert client.get(
        "/admin/dashboard"
    ).json()["total_tickets"] == 0

    # Administrator logout
    assert client.post("/logout").status_code == 200

    assert client.get(
        "/admin/dashboard"
    ).status_code == 401


@pytest.mark.parametrize(
    "payload",
    [
        {"status": "Invalid"},
        {"priority": "Urgent"},
        {"title": "Not permitted"},
        {"status": None},
        {}
    ]
)
def test_invalid_admin_update(
    admin_client,
    payload
):
    response = admin_client.patch(
        "/admin/tickets/1",
        json=payload
    )

    assert response.status_code == 422


def test_admin_update_nonexistent_ticket(
    admin_client
):
    response = admin_client.patch(
        "/admin/tickets/999999",
        json={"status": "Resolved"}
    )

    assert response.status_code == 404