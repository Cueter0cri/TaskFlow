from fastapi import APIRouter, HTTPException
from sqlalchemy import update

from app.dependencies import AUTH_ERRORS, CONFLICT_ERROR, FORBIDDEN_ERROR, CurrentUser, Db
from app.models import User
from app.schemas import PasswordUpdate, Token, UserRead, UserUpdate
from app.security import create_token, hasher, verify_password

router = APIRouter(prefix="/api/users/me", tags=["Личный кабинет"], responses=AUTH_ERRORS)


@router.get("", response_model=UserRead)
def read_profile(user: CurrentUser):
    """Показать профиль текущего пользователя."""
    return user


@router.patch("", response_model=UserRead)
def update_profile(payload: UserUpdate, user: CurrentUser, db: Db):
    """Изменить имя текущего пользователя."""
    user.name = payload.name
    db.commit()
    return user


@router.post("/password", response_model=Token, responses={**FORBIDDEN_ERROR, **CONFLICT_ERROR})
def change_password(payload: PasswordUpdate, user: CurrentUser, db: Db):
    """Проверить текущий пароль, заменить его и выдать новый JWT."""
    old_hash = user.password_hash
    if not verify_password(payload.current_password, old_hash):
        raise HTTPException(403, "Текущий пароль указан неверно.")
    new_hash = hasher.hash(payload.new_password)
    result = db.execute(
        update(User).where(User.id == user.id, User.password_hash == old_hash)
        .values(password_hash=new_hash)
    )
    if result.rowcount != 1:
        raise HTTPException(409, "Пароль уже изменён. Войдите снова.")
    db.commit()
    db.refresh(user)
    return Token(access_token=create_token(user))
