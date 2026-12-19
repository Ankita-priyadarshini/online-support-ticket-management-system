from sqlalchemy import select
from sqlalchemy.orm import Session

from auth import hash_password
from models import User
from schemas import UserRegister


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