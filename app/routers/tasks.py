from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError

from app.dependencies import AUTH_ERRORS, MISSING_ERROR, CurrentUser, Db, ResourceId
from app.models import Priority, Status, Task
from app.routers.categories import owned_category
from app.schemas import TaskCreate, TaskRead, TaskUpdate

router = APIRouter(prefix="/api/tasks", tags=["Задачи"], responses=AUTH_ERRORS)
Sort = Literal["created_desc", "created_asc", "deadline_asc", "deadline_desc"]
sort_orders = {
    "created_desc": (Task.created_at.desc(), Task.id.desc()),
    "created_asc": (Task.created_at.asc(), Task.id.asc()),
    "deadline_asc": (Task.deadline.asc().nulls_last(), Task.id.asc()),
    "deadline_desc": (Task.deadline.desc().nulls_last(), Task.id.desc()),
}


def owned_task(task_id: int, user_id: int, db: Db) -> Task:
    task = db.scalar(select(Task).where(Task.id == task_id, Task.user_id == user_id))
    if task is None:
        raise HTTPException(404, "Задача не найдена.")
    return task


def save_task(db: Db) -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(404, "Категория не найдена.") from None


@router.get("", response_model=list[TaskRead])
def list_tasks(
    user: CurrentUser, db: Db,
    search: Annotated[str, Query(max_length=160, description="Фрагмент названия или описания")] = "",
    status: Status | None = None,
    priority: Priority | None = None,
    category_id: Annotated[int | None, Query(ge=1, le=2**63 - 1)] = None,
    sort: Sort = "created_desc",
):
    """Получить свои задачи с поиском, фильтрами и сортировкой."""
    query = select(Task).where(Task.user_id == user.id)
    if text := search.strip().casefold():
        query = query.where(or_(
            func.casefold(Task.title).contains(text, autoescape=True),
            func.casefold(Task.description).contains(text, autoescape=True),
        ))
    if status is not None:
        query = query.where(Task.status == status)
    if priority is not None:
        query = query.where(Task.priority == priority)
    if category_id is not None:
        query = query.where(Task.category_id == category_id)
    return db.scalars(query.order_by(*sort_orders[sort])).all()


@router.post("", status_code=201, response_model=TaskRead, responses=MISSING_ERROR)
def create_task(payload: TaskCreate, user: CurrentUser, db: Db):
    """Создать задачу и при необходимости назначить свою категорию."""
    if payload.category_id is not None:
        owned_category(payload.category_id, user.id, db)
    task = Task(user_id=user.id, **payload.model_dump())
    db.add(task)
    save_task(db)
    return task


@router.get("/{task_id}", response_model=TaskRead, responses=MISSING_ERROR)
def read_task(task_id: ResourceId, user: CurrentUser, db: Db):
    """Открыть карточку своей задачи."""
    return owned_task(task_id, user.id, db)


@router.patch("/{task_id}", response_model=TaskRead, responses=MISSING_ERROR)
def update_task(task_id: ResourceId, payload: TaskUpdate, user: CurrentUser, db: Db):
    """Изменить указанные поля своей задачи, включая статус."""
    task = owned_task(task_id, user.id, db)
    if payload.category_id is not None:
        owned_category(payload.category_id, user.id, db)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    save_task(db)
    return task


@router.delete("/{task_id}", status_code=204, responses=MISSING_ERROR)
def delete_task(task_id: ResourceId, user: CurrentUser, db: Db):
    """Удалить свою задачу."""
    db.delete(owned_task(task_id, user.id, db))
    db.commit()
