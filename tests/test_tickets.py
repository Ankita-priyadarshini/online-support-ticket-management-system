import pytest


def test_create_ticket(
    authenticated_client,
    ticket_data
):
    response = authenticated_client.post(
        "/tickets",
        json=ticket_data
    )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == ticket_data["title"]
    assert data["status"] == "Open"
    assert data["priority"] == "Medium"
    assert data["user_id"] > 0
    assert "created_at" in data
    assert "updated_at" in data


def test_list_tickets(
    authenticated_client,
    created_ticket
):
    response = authenticated_client.get("/tickets")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == created_ticket["id"]


def test_retrieve_ticket(
    authenticated_client,
    created_ticket
):
    ticket_id = created_ticket["id"]

    response = authenticated_client.get(
        f"/tickets/{ticket_id}"
    )

    assert response.status_code == 200
    assert response.json() == created_ticket


def test_put_ticket(
    authenticated_client,
    created_ticket,
    ticket_data
):
    ticket_id = created_ticket["id"]

    changes = {
        **ticket_data,
        "title": "Updated email issue",
        "priority": "High"
    }

    response = authenticated_client.put(
        f"/tickets/{ticket_id}",
        json=changes
    )

    assert response.status_code == 200
    assert response.json()["title"] == changes["title"]
    assert response.json()["priority"] == "High"
    assert response.json()["status"] == "Open"
    assert response.json()["user_id"] == created_ticket["user_id"]


def test_patch_ticket(
    authenticated_client,
    created_ticket
):
    ticket_id = created_ticket["id"]

    response = authenticated_client.patch(
        f"/tickets/{ticket_id}",
        json={"priority": "High"}
    )

    assert response.status_code == 200

    updated = response.json()

    assert updated["priority"] == "High"

    for field in [
        "id",
        "title",
        "description",
        "category",
        "status",
        "user_id",
        "created_at"
    ]:
        assert updated[field] == created_ticket[field]


def test_delete_ticket(
    authenticated_client,
    created_ticket
):
    ticket_id = created_ticket["id"]

    response = authenticated_client.delete(
        f"/tickets/{ticket_id}"
    )

    assert response.status_code == 200

    response = authenticated_client.get(
        f"/tickets/{ticket_id}"
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "changes",
    [
        {"title": ""},
        {"title": "   "},
        {"description": ""},
        {"description": "   "},
        {"category": "Accounts"},
        {"priority": "Urgent"},
        {"user_id": 999},
        {"status": "Resolved"}
    ]
)
def test_invalid_ticket(
    authenticated_client,
    ticket_data,
    changes
):
    response = authenticated_client.post(
        "/tickets",
        json={**ticket_data, **changes}
    )

    assert response.status_code == 422


def test_missing_title(
    authenticated_client,
    ticket_data
):
    ticket_data.pop("title")

    response = authenticated_client.post(
        "/tickets",
        json=ticket_data
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "method",
    ["GET", "PUT", "PATCH", "DELETE"]
)
def test_nonexistent_ticket(
    authenticated_client,
    ticket_data,
    method
):
    kwargs = {}

    if method == "PUT":
        kwargs["json"] = ticket_data

    elif method == "PATCH":
        kwargs["json"] = {"priority": "High"}

    response = authenticated_client.request(
        method,
        "/tickets/999999",
        **kwargs
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "method,path",
    [
        ("GET", "/tickets"),
        ("GET", "/tickets/1"),
        ("POST", "/tickets"),
        ("PUT", "/tickets/1"),
        ("PATCH", "/tickets/1"),
        ("DELETE", "/tickets/1"),
        ("GET", "/dashboard")
    ]
)
def test_unauthenticated_ticket_access(
    client,
    ticket_data,
    method,
    path
):
    kwargs = {}

    if method in ["POST", "PUT"]:
        kwargs["json"] = ticket_data

    elif method == "PATCH":
        kwargs["json"] = {"priority": "High"}

    response = client.request(
        method,
        path,
        **kwargs
    )

    assert response.status_code == 401


def test_invalid_put_category(
    authenticated_client,
    created_ticket,
    ticket_data
):
    ticket_id = created_ticket["id"]

    response = authenticated_client.put(
        f"/tickets/{ticket_id}",
        json={
            **ticket_data,
            "category": "Invalid"
        }
    )

    assert response.status_code == 422


def test_incomplete_put(
    authenticated_client,
    created_ticket
):
    response = authenticated_client.put(
        f"/tickets/{created_ticket['id']}",
        json={"priority": "High"}
    )

    assert response.status_code == 422


def test_empty_patch(
    authenticated_client,
    created_ticket
):
    response = authenticated_client.patch(
        f"/tickets/{created_ticket['id']}",
        json={}
    )

    assert response.status_code == 422


def test_user_dashboard(
    authenticated_client,
    created_ticket
):
    response = authenticated_client.get(
        "/dashboard"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_tickets"] == 1
    assert data["open_tickets"] == 1
    assert data["in_progress_tickets"] == 0
    assert data["resolved_tickets"] == 0
    assert len(data["recent_tickets"]) == 1
    assert data["user_id"] == created_ticket["user_id"]


def test_empty_dashboard(authenticated_client):

    response = authenticated_client.get(
        "/dashboard"
    )

    assert response.status_code == 200
    assert response.json()["total_tickets"] == 0
    assert response.json()["recent_tickets"] == []


def test_ticket_access_after_logout(
    authenticated_client
):
    assert authenticated_client.post(
        "/logout"
    ).status_code == 200

    assert authenticated_client.get(
        "/tickets"
    ).status_code == 401