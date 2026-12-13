from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import engine, initialize_database, make_engine
from app.routers import auth, categories, stats, tasks, users

FRONTEND = Path(__file__).resolve().parents[1] / "frontend"
FIELD_NAMES = {
    "name": "Имя или название", "email": "Email", "password": "Пароль",
    "current_password": "Текущий пароль", "new_password": "Новый пароль",
    "title": "Название задачи", "description": "Описание", "deadline": "Срок",
    "color": "Цвет", "status": "Статус", "priority": "Приоритет", "category_id": "Категория",
}


def create_app(database_path: Path | None = None) -> FastAPI:
    app_engine = engine if database_path is None else make_engine(database_path)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        initialize_database(app_engine, database_path or settings.database_path)
        try:
            yield
        finally:
            app_engine.dispose()

    app = FastAPI(
        title="TaskFlow API", version="1.0.0", lifespan=lifespan,
        description="REST API для личных задач. Получите JWT через /api/auth/login и вставьте его в Authorize.",
    )
    app.state.engine = app_engine

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, error: RequestValidationError):
        details = []
        for item in error.errors():
            ctx = item.get("ctx") or {}
            field = FIELD_NAMES.get(item["loc"][-1], str(item["loc"][-1]))
            messages = {
                "missing": "Обязательное поле.",
                "string_too_short": f"Минимум символов — {ctx.get('min_length')}.",
                "string_too_long": f"Максимум символов — {ctx.get('max_length')}.",
            }
            details.append({
                "loc": item["loc"], "type": item["type"],
                "msg": f"{field}. {messages.get(item['type'], 'Проверьте значение.')}",
            })
        return JSONResponse(status_code=422, content={"detail": details})

    for router in (auth.router, users.router, tasks.router, categories.router, stats.router):
        app.include_router(router)

    app.mount("/static", StaticFiles(directory=FRONTEND), name="static")

    @app.get("/", include_in_schema=False)
    def dashboard():
        return FileResponse(FRONTEND / "index.html")

    @app.get("/login", include_in_schema=False)
    def login_page():
        return FileResponse(FRONTEND / "login.html")

    @app.get("/register", include_in_schema=False)
    def register_page():
        return FileResponse(FRONTEND / "register.html")

    return app


app = create_app()
