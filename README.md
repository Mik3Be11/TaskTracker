# TaskTracker

Приложение для управления задачами и категориями.

## Технологии

**Frontend**
- React
- JavaScript
- CSS

**Backend**
- Python 3.14
- FastAPI
- SQLAlchemy
- Pydantic

**Database**
- PostgreSQL 19

**Infrastructure**
- Docker
- Docker Compose

## Архитектура

```text
TaskTracker/
├── todo-app-frontend/
├── todo-app-backend/
├── docker-compose.yaml
├── .env.example
├── .gitignore
└── README.md
```

Приложение состоит из трёх сервисов:

- Frontend — пользовательский интерфейс.
- Backend — API и бизнес-логика.
- PostgreSQL — хранение данных.

## Запуск проекта

Необходим Docker Desktop с Docker Compose.

1. Скопировать шаблон настроек:

```powershell
Copy-Item .env.example .env
```

2. При необходимости изменить настройки в `.env`.

3. Запустить приложение:

```powershell
docker compose up -d --build
```

## Адреса

| Сервис | Адрес |
|---|---|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8080 |
| Swagger UI | http://localhost:8080/docs |

## Остановка

```powershell
docker compose down
```

Данные PostgreSQL сохраняются в Docker Volume и не удаляются при обычной остановке контейнеров.

## Структура API

Основные ресурсы:
- Tasks — управление задачами.
- Categories — управление категориями.
