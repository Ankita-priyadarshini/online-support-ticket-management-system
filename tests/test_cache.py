from unittest.mock import patch

from cache import TicketCache, ticket_cache


def test_cache_store_and_retrieve():
    cache = TicketCache(ttl_seconds=300)

    cache.set(1, [{"id": 10}])

    assert cache.get(1) == [{"id": 10}]


def test_cache_miss():
    cache = TicketCache(ttl_seconds=300)

    assert cache.get(1) is None


def test_cache_user_isolation():
    cache = TicketCache(ttl_seconds=300)

    cache.set(1, [{"id": 10}])
    cache.set(2, [{"id": 20}])

    assert cache.get(1) == [{"id": 10}]
    assert cache.get(2) == [{"id": 20}]
    assert cache.get(3) is None


def test_cache_expiry():
    cache = TicketCache(ttl_seconds=300)

    with patch("cache.monotonic", return_value=100):
        cache.set(1, [{"id": 10}])

    with patch("cache.monotonic", return_value=401):
        assert cache.get(1) is None


def test_cache_invalidation():
    cache = TicketCache(ttl_seconds=300)

    cache.set(1, [{"id": 10}])
    cache.set(2, [{"id": 20}])

    cache.invalidate(1)

    assert cache.get(1) is None
    assert cache.get(2) == [{"id": 20}]


def test_cache_clear():
    cache = TicketCache(ttl_seconds=300)

    cache.set(1, [{"id": 10}])
    cache.clear()

    assert cache.get(1) is None


def test_cache_protects_stored_data():
    cache = TicketCache(ttl_seconds=300)

    cache.set(1, [{"id": 10}])

    result = cache.get(1)
    result[0]["id"] = 999

    assert cache.get(1) == [{"id": 10}]


def test_ticket_list_cache_hit(
    authenticated_client,
    created_ticket,
    db_session
):
    first = authenticated_client.get("/tickets")

    assert first.status_code == 200

    with patch.object(
        db_session,
        "scalars",
        side_effect=AssertionError(
            "Ticket database query should not run"
        )
    ) as mocked_query:

        second = authenticated_client.get("/tickets")

        assert second.status_code == 200
        assert second.json() == first.json()

        mocked_query.assert_not_called()


def test_create_invalidates_cache(
    authenticated_client,
    ticket_data
):
    assert authenticated_client.get(
        "/tickets"
    ).json() == []

    response = authenticated_client.post(
        "/tickets",
        json=ticket_data
    )

    assert response.status_code == 201

    tickets = authenticated_client.get(
        "/tickets"
    ).json()

    assert len(tickets) == 1


def test_put_invalidates_cache(
    authenticated_client,
    created_ticket,
    ticket_data
):
    ticket_id = created_ticket["id"]

    authenticated_client.get("/tickets")

    response = authenticated_client.put(
        f"/tickets/{ticket_id}",
        json={
            **ticket_data,
            "priority": "High"
        }
    )

    assert response.status_code == 200

    tickets = authenticated_client.get(
        "/tickets"
    ).json()

    assert tickets[0]["priority"] == "High"


def test_patch_invalidates_cache(
    authenticated_client,
    created_ticket
):
    ticket_id = created_ticket["id"]

    authenticated_client.get("/tickets")

    response = authenticated_client.patch(
        f"/tickets/{ticket_id}",
        json={"priority": "High"}
    )

    assert response.status_code == 200

    tickets = authenticated_client.get(
        "/tickets"
    ).json()

    assert tickets[0]["priority"] == "High"


def test_delete_invalidates_cache(
    authenticated_client,
    created_ticket
):
    ticket_id = created_ticket["id"]

    authenticated_client.get("/tickets")

    response = authenticated_client.delete(
        f"/tickets/{ticket_id}"
    )

    assert response.status_code == 200

    assert authenticated_client.get(
        "/tickets"
    ).json() == []


def test_admin_update_invalidates_owner_cache(
    authenticated_client,
    created_ticket,
    admin_user,
    user_data
):
    client = authenticated_client
    owner_id = created_ticket["user_id"]
    ticket_id = created_ticket["id"]

    client.get("/tickets")

    assert ticket_cache.get(owner_id) is not None

    assert client.post("/logout").status_code == 200

    assert client.post(
        "/login",
        json={
            "email": admin_user.email,
            "password": "Admin@123"
        }
    ).status_code == 200

    response = client.patch(
        f"/admin/tickets/{ticket_id}",
        json={"status": "Resolved"}
    )

    assert response.status_code == 200
    assert ticket_cache.get(owner_id) is None

    assert client.post("/logout").status_code == 200

    assert client.post(
        "/login",
        json={
            "email": user_data["email"],
            "password": user_data["password"]
        }
    ).status_code == 200

    tickets = client.get("/tickets").json()

    assert tickets[0]["status"] == "Resolved"


def test_admin_delete_invalidates_owner_cache(
    authenticated_client,
    created_ticket,
    admin_user
):
    client = authenticated_client
    owner_id = created_ticket["user_id"]
    ticket_id = created_ticket["id"]

    client.get("/tickets")

    assert ticket_cache.get(owner_id) is not None

    assert client.post("/logout").status_code == 200

    assert client.post(
        "/login",
        json={
            "email": admin_user.email,
            "password": "Admin@123"
        }
    ).status_code == 200

    response = client.delete(
        f"/tickets/{ticket_id}"
    )

    assert response.status_code == 200
    assert ticket_cache.get(owner_id) is None