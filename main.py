from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware

from config import settings

from contextlib import asynccontextmanager

from database import Base, engine
import models

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "REST API for managing support tickets with "
        "session-based authentication and role-based authorization."
    ),
    version="1.0.0",
    debug=False,
    lifespan=lifespan
)


app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SESSION_SECRET_KEY,
    session_cookie="support_session",
    max_age=settings.SESSION_MAX_AGE,
    same_site="lax",
    https_only=settings.SESSION_HTTPS_ONLY
)


@app.get("/", tags=["Health"])
def health_check():
    return {
        "service": settings.APP_NAME,
        "status": "ok"
    }