from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import engine, initialize_database
from app.models import Category, Priority, Status, Task, User
from app.security import hasher

DEMO_EMAIL = "demo@taskflow.example.com"
DEMO_PASSWORD = "TaskFlowDemo2026"
CATEGORY_COLORS = {
    "Учёба": "#6957D5", "Работа": "#3B82C4", "Разработка": "#219879", "Личное": "#D28732",
}
TASKS = [
    ("Подготовить отчёт по практике", "Собрать скриншоты интерфейса и описать архитектуру.", "Учёба", Status.IN_PROGRESS, Priority.HIGH, 0),
    ("Сверстать форму обратной связи", "Проверить поля и сообщения об ошибках на мобильном.", "Разработка", Status.TODO, Priority.MEDIUM, 1),
    ("Отправить макеты на согласование", "Приложить ссылку и перечислить открытые вопросы.", "Работа", Status.TODO, Priority.HIGH, 2),
    ("Записаться к стоматологу", "Уточнить свободное время после занятий.", "Личное", Status.TODO, Priority.LOW, 3),
    ("Проверить REST API в Swagger", "Пройти сценарии авторизации, задач и категорий.", "Разработка", Status.IN_PROGRESS, Priority.MEDIUM, 4),
    ("Повторить SQL перед зачётом", "Решить упражнения с JOIN и группировками.", "Учёба", Status.TODO, Priority.HIGH, 7),
    ("Подготовить повестку встречи", "Собрать вопросы команды к пятнице.", "Работа", Status.IN_PROGRESS, Priority.MEDIUM, -2),
    ("Оплатить интернет", "Проверить сумму в личном кабинете провайдера.", "Личное", Status.TODO, Priority.HIGH, -1),
    ("Отправить презентацию преподавателю", "Добавить схему базы и результаты тестирования.", "Учёба", Status.COMPLETED, Priority.MEDIUM, -4),
    ("Обновить список задач команды", "Уточнить сроки и ответственных по проекту.", "Работа", Status.COMPLETED, Priority.MEDIUM, -3),
    ("Настроить локальную базу данных", "Проверить создание таблиц при запуске.", "Разработка", Status.COMPLETED, Priority.HIGH, -5),
    ("Запланировать покупки на неделю", "Составить список продуктов и бытовых мелочей.", "Личное", Status.COMPLETED, Priority.LOW, -2),
    ("Разобрать конспект по базам данных", "Выписать определения и добавить примеры.", "Учёба", Status.COMPLETED, Priority.LOW, -6),
    ("Собрать идеи для портфолио", "Выписать проекты и выбрать два для оформления.", None, Status.TODO, Priority.LOW, None),
]


def seed_demo() -> bool:
    initialize_database(engine, settings.database_path)
    today = date.today()
    with Session(engine) as db:
        if db.scalar(select(User.id).where(User.email == DEMO_EMAIL)) is not None:
            return False
        user = User(name="Анна Смирнова", email=DEMO_EMAIL, password_hash=hasher.hash(DEMO_PASSWORD))
        db.add(user)
        try:
            db.flush()
        except IntegrityError:
            db.rollback()
            if db.scalar(select(User.id).where(User.email == DEMO_EMAIL)) is not None:
                return False
            raise
        categories = {
            name: Category(name=name, color=color, user_id=user.id)
            for name, color in CATEGORY_COLORS.items()
        }
        db.add_all(categories.values())
        db.flush()
        db.add_all(
            Task(
                user_id=user.id, title=title, description=description,
                category_id=categories[category].id if category else None,
                status=status, priority=priority,
                deadline=today + timedelta(days=offset) if offset is not None else None,
            )
            for title, description, category, status, priority, offset in TASKS
        )
        db.commit()
    return True


if __name__ == "__main__":
    if seed_demo():
        print(f"Demo created: {len(CATEGORY_COLORS)} categories, {len(TASKS)} tasks.")
        print(f"Email: {DEMO_EMAIL} | Password: {DEMO_PASSWORD}")
    else:
        print(f"Account {DEMO_EMAIL} already exists. Database unchanged.")
