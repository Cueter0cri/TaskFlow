# REST API

Swagger UI доступен по `/docs`, ReDoc — по `/redoc`, схема — по `/openapi.json`. Для закрытых маршрутов передавайте `Authorization: Bearer <jwt>`. В Swagger JWT из ответа входа можно вставить в окно **Authorize**.

| Метод и путь | Назначение | Пример запроса | Успех |
|---|---|---|---|
| POST `/api/auth/register` | Регистрация | `{"name":"Анна","email":"anna@example.com","password":"ExamplePass123"}` | `201`, пользователь |
| POST `/api/auth/login` | Вход | `{"email":"anna@example.com","password":"ExamplePass123"}` | `200`, JWT |
| GET `/api/users/me` | Профиль | Без тела | `200`, пользователь |
| PATCH `/api/users/me` | Изменение имени | `{"name":"Анна Смирнова"}` | `200`, пользователь |
| POST `/api/users/me/password` | Смена пароля | `{"current_password":"ExamplePass123","new_password":"NewExamplePass123"}` | `200`, новый JWT |
| GET `/api/tasks` | Список задач | `?search=отчёт&priority=high&sort=deadline_asc` | `200`, массив задач |
| POST `/api/tasks` | Создание задачи | `{"title":"Подготовить отчёт","deadline":"2027-01-21"}` | `201`, задача |
| GET `/api/tasks/{task_id}` | Карточка задачи | `/api/tasks/7` | `200`, задача |
| PATCH `/api/tasks/{task_id}` | Изменение задачи | `{"status":"in_progress","category_id":3}` | `200`, задача |
| DELETE `/api/tasks/{task_id}` | Удаление задачи | `/api/tasks/7` | `204`, пустое тело |
| GET `/api/categories` | Список категорий | Без тела | `200`, массив категорий |
| POST `/api/categories` | Создание категории | `{"name":"Учёба","color":"#6957D5"}` | `201`, категория |
| PATCH `/api/categories/{category_id}` | Изменение категории | `{"color":"#3B82C4"}` | `200`, категория |
| DELETE `/api/categories/{category_id}` | Удаление категории | `/api/categories/3` | `204`, пустое тело |
| GET `/api/stats` | Счётчики и ближайшие задачи | `?today=2026-12-13` | `200`, статистика |

## Поиск и даты

- `search` ищет фрагмент в названии и описании с учётом кириллицы и без учёта регистра.
- `status` принимает `todo`, `in_progress`, `completed`. `priority` принимает `low`, `medium`, `high`. `category_id` — положительный идентификатор.
- `sort` принимает `created_desc` (по умолчанию), `created_asc`, `deadline_asc`, `deadline_desc`. При сортировке по срокам задачи без даты идут последними.
- `deadline` передаётся как `YYYY-MM-DD`. При редактировании `null` снимает срок или категорию. Пропущенные поля задачи и категории сохраняют прежнее значение.
- Просроченной считается открытая задача со сроком раньше `today`. В `upcoming` входят до пяти открытых задач со сроком от `today`. По умолчанию API использует дату UTC, а интерфейс передаёт локальную дату браузера.

## Примеры ответов

**Пользователь**

```json
{"id":1,"name":"Анна","email":"anna@example.com","created_at":"2026-12-13T10:00:00Z"}
```

**JWT**

```json
{"access_token":"<jwt>","token_type":"bearer"}
```

**Задача**

```json
{
  "id": 7,
  "user_id": 1,
  "category_id": 3,
  "title": "Подготовить отчёт",
  "description": "",
  "status": "in_progress",
  "priority": "medium",
  "deadline": "2027-01-21",
  "created_at": "2026-12-13T10:10:00Z",
  "updated_at": "2026-12-13T10:12:00Z"
}
```

**Категория**

```json
{"id":3,"user_id":1,"name":"Учёба","color":"#6957D5"}
```

**Статистика**

```json
{"total":4,"completed":1,"in_progress":2,"todo":1,"overdue":1,"completion_percent":25,"upcoming":[]}
```

## Ошибки

| Код | Условие | Пример тела |
|---|---|---|
| 401 | Отсутствует действующий JWT или неверны данные входа | `{"detail":"Войдите в аккаунт."}` |
| 403 | Текущий пароль при смене указан неверно | `{"detail":"Текущий пароль указан неверно."}` |
| 404 | Ресурс отсутствует или принадлежит другому пользователю | `{"detail":"Задача не найдена."}` |
| 409 | Email уже занят или пароль одновременно изменён в другой сессии | `{"detail":"Аккаунт с таким email уже существует."}` |
| 422 | Поле запроса не прошло валидацию | `{"detail":[{"loc":["body","title"],"type":"missing","msg":"Название задачи. Обязательное поле."}]}` |
