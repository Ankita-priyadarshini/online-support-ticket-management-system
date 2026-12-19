import pytest
from pydantic import ValidationError

from schemas import (
    UserRegister,
    TicketCreate,
    TicketUpdate,
    TicketPatch,
    AdminTicketPatch,
    UserResponse
)


VALID_USER = {
    "name": "Asha Rao",
    "email": "asha@example.com",
    "password": "Support@123"
}

VALID_TICKET = {
    "title": "Email issue",
    "description": "Unable to access email",
    "category": "Technical",
    "priority": "Medium"
}


def test_valid_registration():
    user = UserRegister(**VALID_USER)
    assert user.email == "asha@example.com"


@pytest.mark.parametrize(
    "changes",
    [
        {"name": ""},
        {"name": "   "},
        {"email": "invalid-email"},
        {"password": "123"},
        {"password": "        "},
        {"role": "admin"}
    ]
)
def test_invalid_registration(changes):
    with pytest.raises(ValidationError):
        UserRegister(**{**VALID_USER, **changes})


def test_email_normalization():
    user = UserRegister(
        **{
            **VALID_USER,
            "email": "ASHA@EXAMPLE.COM"
        }
    )

    assert user.email == "asha@example.com"


def test_valid_ticket_creation():
    ticket = TicketCreate(**VALID_TICKET)
    assert ticket.title == "Email issue"


@pytest.mark.parametrize(
    "changes",
    [
        {"title": ""},
        {"title": "   "},
        {"description": ""},
        {"description": "   "},
        {"category": "Accounts"},
        {"priority": "Urgent"},
        {"user_id": 99},
        {"status": "Closed"}
    ]
)
def test_invalid_ticket_creation(changes):
    with pytest.raises(ValidationError):
        TicketCreate(**{**VALID_TICKET, **changes})


def test_put_requires_all_fields():
    with pytest.raises(ValidationError):
        TicketUpdate(priority="High")


def test_valid_put():
    ticket = TicketUpdate(**VALID_TICKET)
    assert ticket.priority == "Medium"


def test_valid_patch():
    ticket = TicketPatch(priority="High")

    assert ticket.model_dump(
        exclude_unset=True
    ) == {"priority": "High"}


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"priority": None},
        {"title": None},
        {"priority": "Urgent"},
        {"status": "Closed"},
        {"user_id": 99}
    ]
)
def test_invalid_patch(payload):
    with pytest.raises(ValidationError):
        TicketPatch(**payload)


def test_admin_patch():
    ticket = AdminTicketPatch(
        status="In Progress",
        priority="High"
    )

    assert ticket.status == "In Progress"
    assert ticket.priority == "High"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"status": None},
        {"status": "Invalid"},
        {"priority": "Urgent"},
        {"title": "Unauthorized field"}
    ]
)
def test_invalid_admin_patch(payload):
    with pytest.raises(ValidationError):
        AdminTicketPatch(**payload)


def test_user_response_excludes_password():
    response = UserResponse(
        id=1,
        name="Asha Rao",
        email="asha@example.com",
        role="user",
        is_active=True,
        password="secret-hash"
    )

    assert "password" not in response.model_dump()