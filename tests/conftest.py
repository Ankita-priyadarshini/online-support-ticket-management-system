import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db
from main import app

from auth import hash_password
from models import User

from cache import ticket_cache

@pytest.fixture
def db_session():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    @event.listens_for(test_engine, "connect")
    def enable_foreign_keys(connection, record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autocommit=False,
        autoflush=False
    )

    Base.metadata.create_all(bind=test_engine)

    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()


@pytest.fixture
def client(db_session):

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    test_client = TestClient(
        app,
        raise_server_exceptions=False
    )

    try:
        yield test_client
    finally:
        test_client.close()
        app.dependency_overrides.clear()


@pytest.fixture
def user_data():
    return {
        "name": "Asha Rao",
        "email": "asha@example.com",
        "password": "Support@123"
    }


@pytest.fixture
def authenticated_client(client, user_data):

    response = client.post(
        "/register",
        json=user_data
    )

    assert response.status_code == 201

    response = client.post(
        "/login",
        json={
            "email": user_data["email"],
            "password": user_data["password"]
        }
    )

    assert response.status_code == 200

    return client


@pytest.fixture
def admin_user(db_session):

    admin = User(
        name="Test Administrator",
        email="admin@example.com",
        password=hash_password("Admin@123"),
        role="admin",
        is_active=True
    )

    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)

    return admin


@pytest.fixture
def admin_client(client, admin_user):

    response = client.post(
        "/login",
        json={
            "email": admin_user.email,
            "password": "Admin@123"
        }
    )

    assert response.status_code == 200

    return client


@pytest.fixture
def ticket_data():
    return {
        "title": "Unable to access email",
        "description": "Email displays an access error",
        "category": "Technical",
        "priority": "Medium"
    }


@pytest.fixture
def created_ticket(authenticated_client, ticket_data):

    response = authenticated_client.post(
        "/tickets",
        json=ticket_data
    )

    assert response.status_code == 201

    return response.json()

@pytest.fixture(autouse=True)
def reset_ticket_cache():
    ticket_cache.clear()

    yield

    ticket_cache.clear()