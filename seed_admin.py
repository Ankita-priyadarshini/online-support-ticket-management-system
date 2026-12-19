import getpass
import os

from auth import hash_password
from config import settings
from crud import get_user_by_email
from database import Base, SessionLocal, engine
from models import User
from schemas import UserRegister


def seed_admin():
    Base.metadata.create_all(bind=engine)

    name = os.getenv("ADMIN_NAME", "Administrator")
    email = os.getenv("ADMIN_EMAIL")

    if not email:
        raise RuntimeError(
            "Configure ADMIN_EMAIL in the .env file"
        )

    with SessionLocal() as db:

        existing_user = get_user_by_email(db, email)

        if existing_user:
            if existing_user.role != "admin":
                raise RuntimeError(
                    "Email belongs to a normal user"
                )

            print("Administrator already exists.")
            return

        password = getpass.getpass(
            "Enter administrator password: "
        )

        confirmation = getpass.getpass(
            "Confirm administrator password: "
        )

        if password != confirmation:
            raise ValueError("Passwords do not match")

        admin_data = UserRegister(
            name=name,
            email=email,
            password=password
        )

        admin = User(
            name=admin_data.name,
            email=admin_data.email,
            password=hash_password(admin_data.password),
            role="admin",
            is_active=True
        )

        try:
            db.add(admin)
            db.commit()

            print(
                "Administrator created successfully."
            )

        except Exception:
            db.rollback()
            raise


if __name__ == "__main__":
    seed_admin()