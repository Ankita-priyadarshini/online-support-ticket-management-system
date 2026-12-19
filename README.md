
# Online Support Ticket Management System

A RESTful support ticket management application built using FastAPI, SQLAlchemy, SQLite and Pydantic. The application provides secure session-based authentication, role-based authorization, ticket management, dashboards, caching, logging and automated testing.

## Project Objectives

- Implement secure user registration and authentication.
- Manage authenticated sessions using cookies.
- Enforce user and administrator access restrictions.
- Provide ticket CRUD operations with ownership validation.
- Implement request validation and response serialization.
- Improve ticket retrieval using in-memory caching.
- Maintain application logs and centralized exception handling.
- Verify functionality using Pytest and MagicMock.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Programming language |
| FastAPI | REST API development |
| SQLAlchemy | Object-relational mapping |
| SQLite | Relational database |
| Pydantic | Validation and serialization |
| Starlette SessionMiddleware | Session management |
| Uvicorn | ASGI server |
| Python logging | Application logging |
| Pytest | Automated testing |
| MagicMock | Dependency mocking |
| Swagger UI | API documentation and testing |
| Git and GitHub | Version control |

## Project Structure

```text
online-ticket-support-management-system/
├── main.py
├── config.py
├── database.py
├── models.py
├── schemas.py
├── auth.py
├── crud.py
├── cache.py
├── logging_config.py
├── seed_admin.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── logs/
│   └── application.log
└── tests/
    ├── __init__.py
    ├── conftest.py
    ├── test_schemas.py
    ├── test_auth.py
    ├── test_tickets.py
    ├── test_authorization.py
    ├── test_cache.py
    ├── test_logging.py
    ├── test_mocking.py
    ├── test_exceptions.py
    └── test_security.py
```

The database and application log are generated during execution.

## Database Design

The application contains exactly two database tables.

### Users

| Field | Description |
|---|---|
| id | Primary key |
| name | User name |
| email | Unique email address |
| password | Securely hashed password |
| role | user or admin |
| is_active | Account activation status |
| created_at | Account creation timestamp |

### SupportTickets

| Field | Description |
|---|---|
| id | Primary key |
| title | Ticket title |
| description | Detailed issue description |
| category | Technical, Billing or General |
| priority | Low, Medium or High |
| status | Open, In Progress, Resolved or Closed |
| created_at | Creation timestamp |
| updated_at | Last modification timestamp |
| user_id | Foreign key referencing Users.id |

### Database Relationship

Users and SupportTickets have a one-to-many relationship.

One user can create multiple support tickets, while each support ticket belongs to exactly one user.

Foreign key, unique and check constraints enforce database integrity.

## Installation and Setup

### 1. Clone the repository

Clone this repository and navigate to the project directory.

### 2. Create a virtual environment

```powershell
python -m venv .venv
```

### 3. Activate the virtual environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux or macOS:

```bash
source .venv/bin/activate
```

### 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Configure environment variables

Copy `.env.example` to `.env`.

Generate a secure session secret:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Replace the placeholder SESSION_SECRET_KEY in `.env` with the generated value.

| Variable | Purpose |
|---|---|
| APP_NAME | Application name |
| DATABASE_URL | SQLite database connection |
| SESSION_SECRET_KEY | Secret used to sign session cookies |
| SESSION_MAX_AGE | Session lifetime in seconds |
| SESSION_HTTPS_ONLY | Secure-cookie configuration |
| CACHE_TTL_SECONDS | Cache expiry duration |
| LOG_LEVEL | Application logging level |
| ADMIN_NAME | Administrator name |
| ADMIN_EMAIL | Administrator email |

The `.env` file must not be committed to version control.

For local HTTP development, SESSION_HTTPS_ONLY is false. Enable HTTPS-only cookies when deploying over HTTPS.

### 6. Create an administrator

```bash
python seed_admin.py
```

The administrator name and email are obtained from environment configuration. The administrator password is entered interactively and stored as a secure hash.

Public registration cannot create administrator accounts.

### 7. Start the application

```bash
python -m uvicorn main:app --reload
```

Swagger UI:

http://127.0.0.1:8000/docs

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Application health check |
| POST | /register | Register normal user |
| POST | /login | Authenticate and establish session |
| POST | /logout | Clear authenticated session |
| GET | /me | Retrieve authenticated user |
| GET | /dashboard | Normal user dashboard |
| POST | /tickets | Create support ticket |
| GET | /tickets | Retrieve personal tickets |
| GET | /tickets/{ticket_id} | Retrieve ticket details |
| PUT | /tickets/{ticket_id} | Replace editable ticket fields |
| PATCH | /tickets/{ticket_id} | Partially update ticket |
| DELETE | /tickets/{ticket_id} | Delete ticket |
| GET | /admin/dashboard | Administrator dashboard |
| GET | /admin/users | Retrieve registered users |
| GET | /admin/tickets | Retrieve all tickets |
| PATCH | /admin/tickets/{ticket_id} | Update ticket status or priority |

## Normal User Registration

Execute POST /register using Swagger UI.

Example request:

```json
{
  "name": "Demo User",
  "email": "demo@example.com",
  "password": "Demo@12345"
}
```

Successful registration returns HTTP 201.

Authenticate using POST /login with the registered email and password.

The browser retains the signed session cookie for subsequent authenticated requests.

## Authentication and Session Management

- Passwords are hashed using PBKDF2-HMAC-SHA256.
- Each password uses a randomly generated salt.
- Password verification uses constant-time digest comparison.
- Session cookies are signed and HTTP-only.
- Session data contains the authenticated user ID and role.
- Protected endpoints validate the user's current database state.
- Inactive accounts and invalid sessions are rejected.
- Logout clears the browser session.
- Passwords and password hashes are excluded from API responses.

## Role-Based Authorization

Normal users can create tickets, access their own tickets and view their personal dashboard.

Administrators can view all users and tickets, access the administrator dashboard, update ticket status and priority, and manage existing tickets.

Normal users cannot access administrator endpoints or another user's tickets.

Cross-user access returns HTTP 403.

GET /tickets returns personal tickets. Administrators retrieve all tickets through GET /admin/tickets.

## Ticket Management

- Create tickets with validated category and priority.
- Newly created tickets have Open status.
- Retrieve individual tickets and personal ticket lists.
- PUT replaces all editable ticket fields.
- PATCH updates only explicitly supplied fields.
- Empty PATCH requests and explicit null values are rejected.
- Ticket ownership is obtained from the authenticated session.
- Administrator status updates use a separate validated schema.

## Dashboards

The normal user dashboard provides a personalized welcome message, ticket counts and up to five recent tickets.

The administrator dashboard provides total registered users, total tickets and ticket counts grouped by status.

## Caching

The application uses a dictionary-based in-memory cache for personal ticket lists.

- Cache entries are isolated by user ID.
- Cache entries expire after a configurable TTL.
- Cached responses avoid repeated ticket-list database queries.
- Ticket creation, modification and deletion invalidate the owner's cache.
- Administrator modifications also invalidate the affected owner's cache.

The cache is process-local and intended for the assignment's single-process development environment. It is not a distributed production cache.

## Logging

Application logs are generated at:

```text
logs/application.log
```

The logging system records:

- INFO: Successful authentication, ticket operations, administrator activity and cache events.
- WARNING: Authentication failures, authorization failures, validation errors and missing resources.
- ERROR: Database failures and unexpected exceptions.

Log entries contain timestamps and severity levels. Passwords, password hashes and session secrets are not intentionally logged.

## Exception Handling

| Status Code | Meaning |
|---|---|
| 200 | Successful operation |
| 201 | Resource created |
| 401 | Authentication required or invalid credentials |
| 403 | Forbidden operation |
| 404 | Ticket not found |
| 409 | Duplicate registration |
| 422 | Request validation failure |
| 500 | Database or unexpected application failure |

Database transactions are rolled back on write failures. Internal exception details are excluded from client-facing error responses.

## Automated Testing

Run the complete test suite:

```bash
python -m pytest -q
```

Run MagicMock tests:

```bash
python -m pytest tests/test_mocking.py -v
```

Run controlled exception tests:

```bash
python -m pytest tests/test_exceptions.py -v
```

### Test Results

| Test Category | Passed |
|---|---:|
| Pydantic schema validation | 33 |
| Authentication and sessions | 19 |
| Ticket API operations | 32 |
| Authorization | 25 |
| Caching | 14 |
| Logging | 9 |
| MagicMock | 6 |
| Controlled exception tests | 5 |
| Security and database integrity | 12 |
| Total | 155 |

Final verified result: 155 passed, 0 failed.

One non-blocking Starlette TestClient dependency deprecation warning was reported.

Tests use an isolated in-memory SQLite database and do not modify the application's persistent database.

## MagicMock Testing

FastAPI dependency overrides and MagicMock are used to verify:

- Successful ticket retrieval.
- Ticket-not-found behaviour.
- Successful ticket creation.
- Dependency exception handling.
- Cross-user authorization.
- Transaction rollback on failed database commits.

Tests include explicit response, method invocation and logging assertions.

## Submission Evidence

The accompanying submission package contains:

- 17 positive scenario screenshots.
- 18 negative scenario screenshots.
- 6 controlled exception scenario screenshots.
- Pytest execution summary.
- MagicMock execution evidence.
- Complete generated application logs.
- Scenario-to-log verification sheet.
- Complete application source code.

## Security and Deployment Considerations

This application is designed for local educational use. Production deployment would require HTTPS, additional session revocation controls, rate limiting and a production-appropriate caching strategy.

