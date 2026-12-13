from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, Path, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from app.models import User
from app.schemas import ErrorRead
from app.security import decode_token, token_matches_user

bearer = HTTPBearer(auto_error=False, bearerFormat="JWT")
ResourceId = Annotated[int, Path(ge=1, le=2**63 - 1)]
AUTH_ERRORS = {401: {"model": ErrorRead, "description": "Требуется действующий JWT"}}
MISSING_ERROR = {404: {"model": ErrorRead, "description": "Объект не найден"}}
FORBIDDEN_ERROR = {403: {"model": ErrorRead, "description": "Действие запрещено"}}
CONFLICT_ERROR = {409: {"model": ErrorRead, "description": "Конфликт данных"}}


def unauthorized(detail: str = "Войдите в аккаунт.") -> HTTPException:
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


def get_db(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine, expire_on_commit=False) as session:
        yield session


Db = Annotated[Session, Depends(get_db)]


def get_current_user(
    db: Db, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    if credentials is None:
        raise unauthorized()
    try:
        claims = decode_token(credentials.credentials)
        user_id = int(claims["sub"])
        if not 0 < user_id <= 2**63 - 1:
            raise ValueError
    except (InvalidTokenError, ValueError):
        raise unauthorized("Сессия истекла или недействительна.") from None
    user = db.get(User, user_id)
    if user is None or not token_matches_user(claims, user):
        raise unauthorized("Сессия истекла или недействительна.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
