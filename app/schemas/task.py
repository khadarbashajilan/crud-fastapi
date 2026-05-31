import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class TaskStatusEnum(str, Enum):
    """Mirrors the DB enum so the API docs show valid options."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class TaskCreate(BaseModel):
    """Schema for creating a new task.

    Only title is required; description and status have sensible defaults.
    """
    title: str = Field(..., min_length=1, max_length=255, description="Task title")
    description: Optional[str] = Field(None, max_length=1000, description="Optional details")
    status: TaskStatusEnum = Field(default=TaskStatusEnum.PENDING)


class TaskUpdate(BaseModel):
    """Schema for partially updating a task.

    Every field is optional so the client can send only what changed.
    """
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    status: Optional[TaskStatusEnum] = None


class TaskResponse(BaseModel):
    """Schema returned for every task — matches the DB shape exactly."""
    id: int
    title: str
    description: Optional[str] = None
    status: TaskStatusEnum
    created_at: datetime.datetime
    updated_at: Optional[datetime.datetime] = None

    # Tells Pydantic it can read data from ORM objects (SQLAlchemy models)
    model_config = {"from_attributes": True}
