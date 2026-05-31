"""Task API routes — grouped here so main.py stays clean.

Prefix ``/api/v1`` allows you to version the API without breaking old clients.
"""
from typing import Sequence

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud.task import create_task, delete_task, get_task, get_tasks, update_task
from app.database import get_db
from app.schemas.task import TaskCreate, TaskResponse, TaskUpdate

router = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])


@router.get("/", response_model=list[TaskResponse], status_code=status.HTTP_200_OK)
async def list_tasks(
    skip: int = Query(0, ge=0, description="Number of tasks to skip"),
    limit: int = Query(100, ge=1, le=500, description="Max tasks per page"),
    db: AsyncSession = Depends(get_db),
):
    """Fetch all tasks with pagination. Default: first 100, skip 0."""
    return await get_tasks(db, skip=skip, limit=limit)


@router.get("/{task_id}", response_model=TaskResponse, status_code=status.HTTP_200_OK)
async def retrieve_task(task_id: int, db: AsyncSession = Depends(get_db)):
    """Get a single task by its ID. Returns 404 if it doesn't exist."""
    task = await get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task with id {task_id} not found")
    return task


@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_new_task(data: TaskCreate, db: AsyncSession = Depends(get_db)):
    """Create a new task. The response includes server-generated id and timestamps."""
    return await create_task(db, data)


@router.patch("/{task_id}", response_model=TaskResponse, status_code=status.HTTP_200_OK)
async def partial_update_task(task_id: int, data: TaskUpdate, db: AsyncSession = Depends(get_db)):
    """Partially update a task (send only the fields you want to change)."""
    task = await update_task(db, task_id, data)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task with id {task_id} not found")
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_existing_task(task_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a task. Returns 204 (no content) on success, 404 if not found."""
    deleted = await delete_task(db, task_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Task with id {task_id} not found")
    return None
