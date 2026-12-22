# TaskTracker

Личное и командное приложение для управления задачами. Рабочие пространства изолированы друг от друга; доступ к данным и операциям проверяется на backend по роли участника.

## Возможности

- Вход через Telegram OpenID Connect.
- Личные и групповые рабочие пространства.
- Роли владельца, менеджера и участника.
- Задачи с приоритетом, сроком, категорией и исполнителем.
- Поиск, фильтрация и постраничная загрузка.
- Приглашения, управление участниками и передача владения.

## Стек

| Область | Технологии |
|---|---|
| Frontend | React 19, Vite 8, Phosphor Icons, Axios |
| Backend | Python 3.12, FastAPI, Pydantic 2 |
| Data | PostgreSQL, SQLAlchemy 2, Alembic |
| Cache | Redis локально, Upstash Redis REST в Vercel |
| Authentication | Telegram OIDC, Authlib, HttpOnly session cookie |
| Hosting | Vercel Services, Neon, Upstash |

## Локальный запуск

Требуются Docker Desktop с Docker Compose, Node.js 22.12+ и Python 3.12. Telegram OIDC credentials нужны для проверки реального входа.

1. Создай файл окружения и���q�^