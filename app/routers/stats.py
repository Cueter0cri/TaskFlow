from datetime import date

from fastapi import APIRouter
from sqlalchemy import func, select

from app.dependencies import AUTH_ERRORS, CurrentUser, Db
from app.models import Status, Task, utc_now
from app.schemas import StatsRead

router = APIRouter(prefix="/api/stats", tags=["Статистика"], responses=AUTH_ERRORS)


@router.get("", response_model=StatsRead)
def read_stats(user: CurrentUser, db: Db, today: date | None = None):
    """Получить счётчики и пять ближайших задач на указанную дату или на сегодня по UTC."""
    today = today or utc_now().date()
    mine = Task.user_id == user.id
    open_task = Task.status != Status.COMPLETED
    total, completed, in_progress, overdue = db.execute(
        select(
            func.count(),
            func.count().filter(Task.status == Status.COMPLETED),
            func.count().filter(Task.status == Status.IN_PROGRESS),
            func.count().filter(open_task, Task.deadline < today),
        ).select_from(Task).where(mine)
    ).one()
    upcoming = db.scalars(
        select(Task).where(mine, open_task, Task.deadline >= today)
        .order_by(Task.deadline, Task.id).limit(5)
    ).all()
    return StatsRead(
        total=total, completed=completed, in_progress=in_progress,
        todo=total - completed - in_progress, overdue=overdue,
        completion_percent=round(100 * completed / total) if total else 0,
        upcoming=upcoming,
    )
