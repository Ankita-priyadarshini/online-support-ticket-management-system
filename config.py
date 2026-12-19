import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")


class Settings:
    APP_NAME = os.getenv(
        "APP_NAME",
        "Online Support Ticket Management System"
    )

    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{BASE_DIR / 'support_tickets.db'}"
    )

    SESSION_SECRET_KEY = os.getenv("SESSION_SECRET_KEY")

    SESSION_MAX_AGE = int(
        os.getenv("SESSION_MAX_AGE", "3600")
    )

    SESSION_HTTPS_ONLY = (
        os.getenv("SESSION_HTTPS_ONLY", "false").lower()
        == "true"
    )

    CACHE_TTL_SECONDS = int(
        os.getenv("CACHE_TTL_SECONDS", "300")
    )

    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

    LOG_FILE = BASE_DIR / "logs" / "application.log"

    def __init__(self):
        if (
            not self.SESSION_SECRET_KEY
            or len(self.SESSION_SECRET_KEY) < 32
            or self.SESSION_SECRET_KEY
            == "replace-with-a-secure-random-secret"
        ):
            raise RuntimeError(
                "Configure a secure SESSION_SECRET_KEY."
            )


settings = Settings()