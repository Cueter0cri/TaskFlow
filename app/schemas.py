from datetime import UTC, date, datetime
from typing import Annotated, Literal

from pydantic import (
    MISSING, AfterValidator, BaseModel, ConfigDict, EmailStr, Field, StringConstraints,
    field_validator,
)

from app.models import Priority, Status

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Email = Annotated[EmailStr, AfterValidator(str.casefold)]
Password = Annotated[str, Field(min_length=8, max_length=128)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
Description = Annotated[str, Field(max_length=4000)]
CategoryName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
Color = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]
ObjectId = Annotated[int, Field(ge=1, le=2**63 - 1)]


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    @field_validator("created_at", "updated_at", check_fields=False)
    @classmethod
    def serialize_as_utc(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value


class Login(BaseModel):
    email: Email
    password: Annotated[str, Field(min_length=1, max_length=128)]


class Register(BaseModel):
    name: Name
    email: Email
    password: Password


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class UserRead(Output):
    id: int
    name: str
    email: EmailStr
    created_at: datetime


class UserUpdate(BaseModel):
    name: Name


class PasswordUpdate(BaseModel):
    current_password: Annotated[str, Field(min_length=1, max_length=128)]
    new_password: Password


class CategoryCreate(BaseModel):
    name: CategoryName
    color: Color = "#6957D5"


class CategoryUpdate(BaseModel):
    name: CategoryName | MISSING = MISSING
    color: Color | MISSING = MISSING


class CategoryRead(Output):
    id: int
    user_id: int
    name: str
    color: str


class TaskCreate(BaseModel):
    title: Title
    description: Description = ""
    status: Status = Status.TODO
    priority: Priority = Priority.MEDIUM
    category_id: ObjectId | None = None
    deadline: date | None = None


class TaskUpdate(BaseModel):
    title: Title | MISSING = MISSING
    description: Description | MISSING = MISSING
    status: Status | MISSING = MISSING
    priority: Priority | MISSING = MISSING
    category_id: ObjectId | None = None
    deadline: date | None = None


class TaskRead(Output):
    id: int
    user_id: int
    category_id: int | None
    title: str
    description: str
    status: Status
    priority: Priority
    deadline: date | None
    created_at: datetime
    updated_at: datetime


class StatsRead(BaseModel):
    total: int
    completed: int
    in_progress: int
    todo: int
    overdue: int
    completion_percent: int
    upcoming: list[TaskRead]


class ErrorRead(BaseModel):
    detail: str
