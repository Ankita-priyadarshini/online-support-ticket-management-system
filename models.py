from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text
)
from sqlalchemy.orm import relationship

from database import Base


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "Users"

    __table_args__ = (
        CheckConstraint(
            "role IN ('user', 'admin')",
            name="ck_users_role"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)

    email = Column(
        String(254),
        unique=True,
        index=True,
        nullable=False
    )

    password = Column(String(255), nullable=False)

    role = Column(
        String(10),
        nullable=False,
        default="user"
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True
    )

    created_at = Column(
        DateTime,
        nullable=False,
        default=utc_now
    )

    tickets = relationship(
        "SupportTicket",
        back_populates="user"
    )


class SupportTicket(Base):
    __tablename__ = "SupportTickets"

    __table_args__ = (
        CheckConstraint(
            "category IN ('Technical', 'Billing', 'General')",
            name="ck_tickets_category"
        ),
        CheckConstraint(
            "priority IN ('Low', 'Medium', 'High')",
            name="ck_tickets_priority"
        ),
        CheckConstraint(
            "status IN ('Open', 'In Progress', 'Resolved', 'Closed')",
            name="ck_tickets_status"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)

    category = Column(String(20), nullable=False)

    priority = Column(String(10), nullable=False)

    status = Column(
        String(20),
        nullable=False,
        default="Open"
    )

    created_at = Column(
        DateTime,
        nullable=False,
        default=utc_now
    )

    updated_at = Column(
        DateTime,
        nullable=False,
        default=utc_now,
        onupdate=utc_now
    )

    user_id = Column(
        Integer,
        ForeignKey("Users.id"),
        nullable=False,
        index=True
    )

    user = relationship(
        "User",
        back_populates="tickets"
    )