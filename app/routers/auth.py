from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.dependencies import AUTH_ERRORS, CONFLICT_ERROR, Db, unauthorized
from app.models import User
from app.schemas import Login, Register, Token, UserRead
from app.security import create_token, dummy_hash, hasher, verify_password

router = APIRouter(prefix="/api/auth", tags=["Аутентификация"])


@router.post("/register", status_code=201, response_model=UserRead, responses=CONFLICT_ERROR)
def register(payload: Register, db: Db):
    """Создать аккаунт с уникальным email."""
    user = User(name=payload.name, email=payload.email, password_hash=hasher.hash(payload.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Аккаунт с таким email уже существует.") from None
    return user


@router.post("/login", response_model=Token, responses=AUTH_ERRORS)
def login(payload: Login, db: Db):
    """Проверить пароль и выдать JWT с ограниченным сроком действия."""
    user = db.scalar(select(User).where(User.email == payload.email))
    if not verify_password(payload.password, user.password_hash if user else dummy_hash) or user is None:
        raise unauthorized("Неверный email или пароль.")
    return Token(access_token=create_token(user))
