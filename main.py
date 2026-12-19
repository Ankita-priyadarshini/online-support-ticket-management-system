from contextlib import asynccontextmanager

from fastapi import (
    Depends,
    FastAPI,
    HTTPException,
    Request,
    status
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from auth import get_current_user, verify_password
from config import settings
from crud import create_user, get_user_by_email
from database import Base, engine, get_db
from models import User
from schemas import (
    LoginResponse,
    MessageResponse,
    UserLogin,
    UserRegister,
    UserResponse
)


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


@app.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Authentication"]
)
def register(
    user_data: UserRegister,
    db: Session = Depends(get_db)
):
    if get_user_by_email(db, user_data.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered"
        )

    try:
        return create_user(db, user_data)

    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered"
        )


@app.post(
    "/login",
    response_model=LoginResponse,
    tags=["Authentication"]
)
def login(
    credentials: UserLogin,
    request: Request,
    db: Session = Depends(get_db)
):
    user = get_user_by_email(
        db,
        credentials.email
    )

    if (
        user is None
        or not verify_password(
            credentials.password,
            user.password
        )
        or not user.is_active
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid login credentials"
        )

    request.session.clear()

    request.session["user_id"] = user.id
    request.session["role"] = user.role

    return {
        "message": "Login successful",
        "user": user
    }


@app.post(
    "/logout",
    response_model=MessageResponse,
    tags=["Authentication"]
)
def logout(
    request: Request,
    current_user: User = Depends(get_current_user)
):
    request.session.clear()

    return {
        "message": "Logout successful"
    }


@app.get(
    "/me",
    response_model=UserResponse,
    tags=["Authentication"]
)
def get_me(
    current_user: User = Depends(get_current_user)
):
    return current_user