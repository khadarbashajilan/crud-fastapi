"""CRUD operations for the Task model.

Each function accepts a session + data and returns the ORM result.
This layer is where you'd add caching, permission checks, or audit logs later.
"""
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task
from app.schemas.task import TaskCreate, TaskUpdate


async def get_tasks(
    db: AsyncSession, skip: int = 0, limit: int = 100
) -> Sequence[Task]:
    """Return a paginated list of tasks, newest first."""
    result = await db.execute(select(Task).offset(skip).limit(limit).order_by(Task.created_at.desc()))
    return result.scalars().all()


async def get_task(db: AsyncSession, task_id: int) -> Task | None:
    """Return a single task by ID, or None if not found."""
    result = await db.execute(select(Task).where(Task.id == task_id))
    return result.scalar_one_or_none()


async def create_task(db: AsyncSession, data: TaskCreate) -> Task:
    """Insert a new task and return it with the generated id/timestamps."""
    task = Task(**data.model_dump())
    db.add(task)
    await db.flush()           # pushes to DB so id/timestamps are populated
    await db.refresh(task)     # reloads the row so we have server-generated values
    return task


async def update_task(db: AsyncSession, task_id: int, data: TaskUpdate) -> Task | None:
    """Apply a partial update to an existing task. Returns None if not found."""
    task = await get_task(db, task_id)
    if not task:
        return None

    # Only overwrite fields that were explicitly sent by the client
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(task, field, value)

    await db.flush()
    await db.refresh(task)
    return task


async def delete_task(db: AsyncSession, task_id: int) -> bool:
    """Delete a task by ID. Returns True if deleted, False if not found."""
    task = await get_task(db, task_id)
    if not task:
        return False

    await db.delete(task)
    await db.flush()
    return True
