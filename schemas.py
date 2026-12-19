from datetime import datetime
from enum import Enum
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
    model_validator
)


# Allowed values

class Category(str, Enum):
    TECHNICAL = "Technical"
    BILLING = "Billing"
    GENERAL = "General"


class Priority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class TicketStatus(str, Enum):
    OPEN = "Open"
    IN_PROGRESS = "In Progress"
    RESOLVED = "Resolved"
    CLOSED = "Closed"


class Role(str, Enum):
    USER = "user"
    ADMIN = "admin"


# Reusable validated string types

Name = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=100
    )
]

Title = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=200
    )
]

Description = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=5000
    )
]


# Common request configuration

class RequestSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")


# Authentication schemas

class UserRegister(RequestSchema):
    name: Name
    email: EmailStr
    password: str = Field(
        min_length=8,
        max_length=128,
        repr=False
    )

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return value.lower()

    @field_validator("password")
    @classmethod
    def validate_password(cls, value):
        if not value.strip():
            raise ValueError("Password cannot be blank")
        return value


class UserLogin(RequestSchema):
    email: EmailStr
    password: str = Field(
        min_length=1,
        max_length=128,
        repr=False
    )

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return value.lower()


# User response schema

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    role: Role
    is_active: bool


# Ticket creation schema

class TicketCreate(RequestSchema):
    title: Title
    description: Description
    category: Category
    priority: Priority


# Complete ticket update schema

class TicketUpdate(RequestSchema):
    title: Title
    description: Description
    category: Category
    priority: Priority


# Common partial update validation

class PartialUpdateSchema(RequestSchema):

    @model_validator(mode="after")
    def validate_partial_update(self):
        if not self.model_fields_set:
            raise ValueError(
                "At least one field must be provided"
            )

        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(
                    f"{field_name} cannot be null"
                )

        return self


# Partial ticket update schema

class TicketPatch(PartialUpdateSchema):
    title: Title | None = None
    description: Description | None = None
    category: Category | None = None
    priority: Priority | None = None


# Administrator ticket update schema

class AdminTicketPatch(PartialUpdateSchema):
    status: TicketStatus | None = None
    priority: Priority | None = None


# Ticket response schema

class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    category: Category
    priority: Priority
    status: TicketStatus
    user_id: int
    created_at: datetime
    updated_at: datetime


# Administrator ticket response

class AdminTicketResponse(TicketResponse):
    user: UserResponse


# User dashboard response

class UserDashboardResponse(BaseModel):
    message: str
    user_id: int
    user_name: str
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    recent_tickets: list[TicketResponse]


# Administrator dashboard response

class AdminDashboardResponse(BaseModel):
    total_users: int
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    closed_tickets: int


# Generic operation response

class MessageResponse(BaseModel):
    message: str


# Login response

class LoginResponse(MessageResponse):
    user: UserResponse