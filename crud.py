from sqlalchemy import select
from sqlalchemy.orm import Session

from auth import hash_password
from models import User
from schemas import UserRegister

from sqlalchemy import func
from sqlalchemy.orm import selectinload

from models import SupportTicket, utc_now
from schemas import TicketCreate

from cache import ticket_cache
from logging_config import logger
from schemas import TicketResponse

def get_user_by_email(
    db: Session,
    email: str
) -> User | None:

    statement = select(User).where(
        User.email == email.lower()
    )

    return db.execute(
        statement
    ).scalar_one_or_none()


def create_user(
    db: Session,
    user_data: UserRegister
) -> User:

    user = User(
        name=user_data.name,
        email=user_data.email,
        password=hash_password(user_data.password),
        role="user",
        is_active=True
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)

        return user

    except Exception:
        db.rollback()
        raise


# Ticket database operations

def create_ticket(
    db: Session,
    ticket_data: TicketCreate,
    user_id: int
) -> SupportTicket:

    ticket = SupportTicket(
        **ticket_data.model_dump(mode="json"),
        user_id=user_id,
        status="Open"
    )

    try:
        db.add(ticket)
        db.commit()

    except Exception:
        db.rollback()
        raise

    ticket_cache.invalidate(user_id)

    db.refresh(ticket)

    logger.info(
        "TICKET CREATED | ticket_id=%s | user_id=%s",
        ticket.id,
        user_id
    )

    return ticket

def get_user_tickets(
    db: Session,
    user_id: int
) -> list[dict]:

    cached_tickets = ticket_cache.get(user_id)

    if cached_tickets is not None:
        return cached_tickets

    statement = (
        select(SupportTicket)
        .where(SupportTicket.user_id == user_id)
        .order_by(
            SupportTicket.created_at.desc(),
            SupportTicket.id.desc()
        )
    )

    tickets = list(db.scalars(statement).all())

    serialized_tickets = [
        TicketResponse.model_validate(ticket).model_dump(
            mode="json"
        )
        for ticket in tickets
    ]

    ticket_cache.set(user_id, serialized_tickets)

    return serialized_tickets

def get_ticket_by_id(
    db: Session,
    ticket_id: int
) -> SupportTicket | None:

    return db.get(SupportTicket, ticket_id)


def update_ticket(
    db: Session,
    ticket: SupportTicket,
    changes: dict
) -> SupportTicket:

    owner_id = ticket.user_id
    ticket_id = ticket.id

    try:
        for field, value in changes.items():
            setattr(ticket, field, value)

        ticket.updated_at = utc_now()

        db.commit()

    except Exception:
        db.rollback()
        raise

    ticket_cache.invalidate(owner_id)

    db.refresh(ticket)

    logger.info(
        "TICKET UPDATED | ticket_id=%s | owner_id=%s",
        ticket_id,
        owner_id
    )

    return ticket

def delete_ticket(
    db: Session,
    ticket: SupportTicket
) -> None:

    owner_id = ticket.user_id
    ticket_id = ticket.id

    try:
        db.delete(ticket)
        db.commit()

    except Exception:
        db.rollback()
        raise

    ticket_cache.invalidate(owner_id)

    logger.info(
        "TICKET DELETED | ticket_id=%s | owner_id=%s",
        ticket_id,
        owner_id
    )

# Administrator database operations

def get_all_users(db: Session) -> list[User]:

    statement = select(User).order_by(User.id)

    return list(db.scalars(statement).all())


def get_all_tickets(
    db: Session
) -> list[SupportTicket]:

    statement = (
        select(SupportTicket)
        .options(selectinload(SupportTicket.user))
        .order_by(
            SupportTicket.created_at.desc(),
            SupportTicket.id.desc()
        )
    )

    return list(db.scalars(statement).all())


# Dashboard database operations

def get_ticket_statistics(
    db: Session,
    user_id: int | None = None
) -> dict:

    statement = select(
        SupportTicket.status,
        func.count(SupportTicket.id)
    )

    if user_id is not None:
        statement = statement.where(
            SupportTicket.user_id == user_id
        )

    statement = statement.group_by(
        SupportTicket.status
    )

    counts = dict(db.execute(statement).all())

    return {
        "total_tickets": sum(counts.values()),
        "open_tickets": counts.get("Open", 0),
        "in_progress_tickets": counts.get(
            "In Progress", 0
        ),
        "resolved_tickets": counts.get("Resolved", 0),
        "closed_tickets": counts.get("Closed", 0)
    }


def get_recent_tickets(
    db: Session,
    user_id: int,
    limit: int = 5
) -> list[SupportTicket]:

    statement = (
        select(SupportTicket)
        .where(SupportTicket.user_id == user_id)
        .order_by(
            SupportTicket.created_at.desc(),
            SupportTicket.id.desc()
        )
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def count_users(db: Session) -> int:

    statement = select(func.count(User.id))

    return db.scalar(statement) or 0