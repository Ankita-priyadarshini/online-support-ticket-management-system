import hashlib
import hmac
import secrets

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from database import get_db
from models import User

from models import SupportTicket

HASH_ITERATIONS = 600_000


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        HASH_ITERATIONS
    ).hex()

    return (
        f"pbkdf2_sha256${HASH_ITERATIONS}"
        f"${salt}${password_hash}"
    )


def verify_password(
    password: str,
    stored_password: str
) -> bool:
    try:
        algorithm, iterations, salt, expected_hash = (
            stored_password.split("$")
        )

        if algorithm != "pbkdf2_sha256":
            return False

        actual_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt),
            int(iterations)
        ).hex()

        return hmac.compare_digest(
            actual_hash,
            expected_hash
        )

    except (ValueError, TypeError):
        return False


def get_current_user(
    request: Request,
    db: Session = Depends(get_db)
) -> User:

    user_id = request.session.get("user_id")
    role = request.session.get("role")

    if not user_id or not role:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )

    user = db.get(User, user_id)

    if (
        user is None
        or not user.is_active
        or user.role != role
    ):
        request.session.clear()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session"
        )

    return user


def require_user(
    current_user: User = Depends(get_current_user)
) -> User:

    if current_user.role != "user":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "You do not have permission "
                "to access this resource"
            )
        )

    return current_user


def require_admin(
    current_user: User = Depends(get_current_user)
) -> User:

    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "You do not have permission "
                "to access this resource"
            )
        )

    return current_user

def ensure_ticket_access(
    ticket: SupportTicket | None,
    current_user: User
) -> SupportTicket:

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )

    if (
        current_user.role != "admin"
        and ticket.user_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "You do not have permission "
                "to access this resource"
            )
        )

    return ticket