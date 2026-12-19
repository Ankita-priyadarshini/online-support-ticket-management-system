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

import crud

from auth import (
    ensure_ticket_access,
    require_user,
    require_admin
)

from schemas import (
    TicketCreate,
    TicketUpdate,
    TicketPatch,
    TicketResponse,
    AdminTicketPatch,
    AdminTicketResponse,
    UserDashboardResponse,
    AdminDashboardResponse
)

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from logging_config import logger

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

# Safe request context for logging

def request_context(request: Request):
    route = request.scope.get("route")

    path = getattr(route, "path", "<unmatched>")

    return f"{request.method} {path}"


# HTTP exception handler

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException
):
    log = (
        logger.error
        if exc.status_code >= 500
        else logger.warning
    )

    log(
        "HTTP ERROR | %s | status=%s",
        request_context(request),
        exc.status_code
    )

    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=exc.headers
    )


# Request validation exception handler

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):
    logger.warning(
        "VALIDATION ERROR | %s | errors=%s",
        request_context(request),
        len(exc.errors())
    )

    safe_errors = []

    for error in exc.errors():
        safe_errors.append({
            "loc": list(error["loc"]),
            "msg": error["msg"],
            "type": error["type"]
        })

    return JSONResponse(
        status_code=422,
        content={"detail": safe_errors}
    )


# Database exception handler

@app.exception_handler(SQLAlchemyError)
async def database_exception_handler(
    request: Request,
    exc: SQLAlchemyError
):
    logger.error(
        "DATABASE ERROR | %s | exception=%s",
        request_context(request),
        type(exc).__name__
    )

    return JSONResponse(
        status_code=500,
        content={
            "detail": "A database error occurred"
        }
    )


# Unexpected exception handler

@app.exception_handler(Exception)
async def unexpected_exception_handler(
    request: Request,
    exc: Exception
):
    logger.error(
        "UNEXPECTED ERROR | %s | exception=%s",
        request_context(request),
        type(exc).__name__
    )

    return JSONResponse(
        status_code=500,
        content={
            "detail": "An unexpected error occurred"
        }
    )


# Successful request logging

@app.middleware("http")
async def log_successful_requests(
    request: Request,
    call_next
):
    response = await call_next(request)

    if 200 <= response.status_code < 300:

        logger.info(
            "REQUEST SUCCESS | %s | status=%s",
            request_context(request),
            response.status_code
        )

    return response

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
        user = create_user(db, user_data)

        logger.info(
            "USER REGISTERED | user_id=%s",
            user.id
        )

        return user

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
        logger.warning("LOGIN FAILED | Invalid credentials")

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid login credentials"
        )

    request.session.clear()

    request.session["user_id"] = user.id
    request.session["role"] = user.role

    logger.info(
        "LOGIN SUCCESS | user_id=%s | role=%s",
        user.id,
        user.role
    )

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

    logger.info(
        "LOGOUT SUCCESS | user_id=%s | role=%s",
        current_user.id,
        current_user.role
    )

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

# Support ticket endpoints

@app.post(
    "/tickets",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Tickets"]
)
def create_support_ticket(
    ticket_data: TicketCreate,
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db)
):
    return crud.create_ticket(
        db,
        ticket_data,
        current_user.id
    )


@app.get(
    "/tickets",
    response_model=list[TicketResponse],
    tags=["Tickets"]
)
def list_support_tickets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return crud.get_user_tickets(
        db,
        current_user.id
    )


@app.get(
    "/tickets/{ticket_id}",
    response_model=TicketResponse,
    tags=["Tickets"]
)
def retrieve_support_ticket(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ticket = crud.get_ticket_by_id(db, ticket_id)

    return ensure_ticket_access(
        ticket,
        current_user
    )


@app.put(
    "/tickets/{ticket_id}",
    response_model=TicketResponse,
    tags=["Tickets"]
)
def replace_support_ticket(
    ticket_id: int,
    ticket_data: TicketUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ticket = ensure_ticket_access(
        crud.get_ticket_by_id(db, ticket_id),
        current_user
    )

    changes = ticket_data.model_dump(mode="json")

    return crud.update_ticket(
        db,
        ticket,
        changes
    )


@app.patch(
    "/tickets/{ticket_id}",
    response_model=TicketResponse,
    tags=["Tickets"]
)
def patch_support_ticket(
    ticket_id: int,
    ticket_data: TicketPatch,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ticket = ensure_ticket_access(
        crud.get_ticket_by_id(db, ticket_id),
        current_user
    )

    changes = ticket_data.model_dump(
        exclude_unset=True,
        mode="json"
    )

    return crud.update_ticket(
        db,
        ticket,
        changes
    )


@app.delete(
    "/tickets/{ticket_id}",
    response_model=MessageResponse,
    tags=["Tickets"]
)
def remove_support_ticket(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ticket = ensure_ticket_access(
        crud.get_ticket_by_id(db, ticket_id),
        current_user
    )

    crud.delete_ticket(db, ticket)

    return {
        "message": "Ticket deleted successfully"
    }

# Normal user dashboard

@app.get(
    "/dashboard",
    response_model=UserDashboardResponse,
    tags=["Dashboard"]
)
def user_dashboard(
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db)
):
    statistics = crud.get_ticket_statistics(
        db,
        current_user.id
    )

    return {
        "message": f"Welcome, {current_user.name}!",
        "user_id": current_user.id,
        "user_name": current_user.name,
        **statistics,
        "recent_tickets": crud.get_recent_tickets(
            db,
            current_user.id
        )
    }


# Administrator endpoints

@app.get(
    "/admin/dashboard",
    response_model=AdminDashboardResponse,
    tags=["Administrator"]
)
def admin_dashboard(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    return {
        "total_users": crud.count_users(db),
        **crud.get_ticket_statistics(db)
    }


@app.get(
    "/admin/users",
    response_model=list[UserResponse],
    tags=["Administrator"]
)
def admin_list_users(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    return crud.get_all_users(db)


@app.get(
    "/admin/tickets",
    response_model=list[AdminTicketResponse],
    tags=["Administrator"]
)
def admin_list_tickets(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    return crud.get_all_tickets(db)


@app.patch(
    "/admin/tickets/{ticket_id}",
    response_model=TicketResponse,
    tags=["Administrator"]
)
def admin_update_ticket(
    ticket_id: int,
    ticket_data: AdminTicketPatch,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    ticket = ensure_ticket_access(
        crud.get_ticket_by_id(db, ticket_id),
        current_user
    )

    changes = ticket_data.model_dump(
        exclude_unset=True,
        mode="json"
    )

    updated_ticket = crud.update_ticket(
        db,
        ticket,
        changes
    )

    logger.info(
        "ADMIN TICKET UPDATE | admin_id=%s | ticket_id=%s",
        current_user.id,
        ticket_id
    )

    return updated_ticket