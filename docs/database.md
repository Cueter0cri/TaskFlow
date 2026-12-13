# База данных

Три таблицы создаются при запуске. SQLite проверяет внешние ключи на каждом соединении. Даты создания и обновления записываются по UTC и возвращаются в API с часовым поясом UTC. Срок задачи хранится как календарная дата.

```mermaid
erDiagram
    USERS ||--o{ CATEGORIES : owns
    USERS ||--o{ TASKS : owns
    CATEGORIES o|--o{ TASKS : groups
    USERS {
        int id PK
        string name
        string email UK
        string password_hash
        datetime created_at
    }
    CATEGORIES {
        int id PK
        int user_id FK
        string name
        string color
    }
    TASKS {
        int id PK
        int user_id FK
        int category_id FK "NULL разрешён"
        string title
        text description
        string status
        string priority
        date deadline "NULL разрешён"
        datetime created_at
        datetime updated_at
    }
```

| Таблица | Поля и правила |
|---|---|
| `users` | `id` — первичный ключ, `name` — имя до 80 символов, `email` — уникальный адрес в нижнем регистре, `password_hash` — хеш Argon2id, `created_at` — время регистрации |
| `categories` | `id` — первичный ключ, `user_id` — владелец, `name` — название до 60 символов, `color` — цвет в формате `#RRGGBB` |
| `tasks` | `id` — первичный ключ, `user_id` — владелец, `category_id` — необязательная категория, `title` — название до 160 символов, `description` — описание до 4000 символов, `status` и `priority` — перечисления, `deadline` — необязательный срок, `created_at` и `updated_at` — время создания и редактирования |

`user_id` в задачах и категориях имеет индекс и каскадное удаление через `ON DELETE CASCADE`. Внешний ключ `tasks.category_id` индексируется и использует `ON DELETE SET NULL`. Соответствие владельцев задачи и категории проверяет API при назначении категории.
