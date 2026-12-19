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

    return crud.update_ticket(
        db,
        ticket,
        changes
    )