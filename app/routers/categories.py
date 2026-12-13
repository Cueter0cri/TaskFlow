from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select

from app.dependencies import AUTH_ERRORS, MISSING_ERROR, CurrentUser, Db, ResourceId
from app.models import Category
from app.schemas import CategoryCreate, CategoryRead, CategoryUpdate

router = APIRouter(prefix="/api/categories", tags=["Категории"], responses=AUTH_ERRORS)


def owned_category(category_id: int, user_id: int, db: Db) -> Category:
    category = db.scalar(select(Category).where(Category.id == category_id, Category.user_id == user_id))
    if category is None:
        raise HTTPException(404, "Категория не найдена.")
    return category


@router.get("", response_model=list[CategoryRead])
def list_categories(user: CurrentUser, db: Db):
    """Получить категории текущего пользователя."""
    return db.scalars(
        select(Category).where(Category.user_id == user.id).order_by(func.casefold(Category.name), Category.id)
    ).all()


@router.post("", status_code=201, response_model=CategoryRead)
def create_category(payload: CategoryCreate, user: CurrentUser, db: Db):
    """Создать категорию с выбранным цветом."""
    category = Category(user_id=user.id, **payload.model_dump())
    db.add(category)
    db.commit()
    return category


@router.patch("/{category_id}", response_model=CategoryRead, responses=MISSING_ERROR)
def update_category(category_id: ResourceId, payload: CategoryUpdate, user: CurrentUser, db: Db):
    """Изменить название или цвет своей категории."""
    category = owned_category(category_id, user.id, db)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(category, field, value)
    db.commit()
    return category


@router.delete("/{category_id}", status_code=204, responses=MISSING_ERROR)
def delete_category(category_id: ResourceId, user: CurrentUser, db: Db):
    """Удалить категорию и сохранить связанные задачи."""
    db.delete(owned_category(category_id, user.id, db))
    db.commit()
