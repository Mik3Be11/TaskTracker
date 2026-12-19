# TaskTracker

Приложение для управления задачами и категориями.

## Стек

- Frontend: React, JavaScript
- Backend: Python, FastAPI, SQLAlchemy, Pydantic
- База данных: PostgreSQL
- Кэш: Redis
- Запуск: Docker Compose

## Запуск

Нужен Docker Desktop с Docker Compose.

Создай `.env` из шаблона:

```powershell
Copy-Item .env.example .env
```

Запусти приложение:

```bash
docker compose up -d --build
```

## Адреса

| Сервис | Адрес |
|---|---|
| Frontend | http://localhost:3000 |
| Backend | http://localhost:8080 |
| Swagger | http://localhost:8080/docs |

## Как устроен backend

Запрос проходит через Router, Service и Repository.

- PostgreSQL хранит задачи и категории.
- Redis кэширует их списки на один час.
- После изменения данных соответствующий ключ кэша удаляется.

PostgreSQL — основное хранилище. При недоступности Redis backend получает данные непосредственно из базы.

## API

Два ресурса: `/tasks` и `/categories`.

Для каждого доступны создание, получение списка, изменение и удаление записей. Полные схемы запросов и ответов находятся в Swagger.

## Остановка

```bash
docker compose down
```

Данные PostgreSQL сохраняются в Docker Volume. Команда `docker compose down -v` также удаляет этот том и данные в нём.