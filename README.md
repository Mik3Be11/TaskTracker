# TaskTracker

TaskTracker — приложение для управления личными и командными задачами.
Пользователи работают в личных и групповых пространствах; доступ к данным
определяется ролью участника на backend.

## Возможности

- Авторизация через Telegram OpenID Connect.
- Личные и групповые рабочие пространства.
- Роли участников: `owner`, `manager`, `member`.
- Приглашения по одноразовым ссылкам с ограниченным сроком действия.
- Задачи с приоритетом, сроком, категорией и исполнителем.
- Управление категориями, участниками и ролями.
- Поиск, фильтрация и постраничная загрузка задач.

## Технологии

| Область | Технологии |
| --- | --- |
| Frontend | React 19, Vite 8, Axios, Phosphor Icons |
| Backend | Python 3.12, FastAPI, Pydantic 2 |
| Доступ к данным | SQLAlchemy 2, Alembic, PostgreSQL |
| Кэш | Redis, Upstash Redis REST |
| Авторизация | Telegram OIDC, Authlib, HttpOnly session cookie |
| Развёртывание | Docker Compose, Vercel Services |

## Локальный запуск

Требуются Docker Desktop с Docker Compose и Git.

1. Скопируй шаблон переменных окружения:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Заполни в `.env` значения PostgreSQL, Telegram OIDC и сессионного секрета.
   Секрет можно создать командой:

   ```powershell
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```

3. Запусти PostgreSQL и Redis:

   ```powershell
   docker compose up -d db redis
   ```

4. Примени миграции:

   ```powershell
   docker compose run --rm backend alembic upgrade head
   ```

5. Запусти приложение:

   ```powershell
   docker compose up -d --build backend frontend
   ```

Frontend доступен на [http://localhost:3000](http://localhost:3000). Backend
health check — [http://localhost:8080/health](http://localhost:8080/health),
Swagger UI — [http://localhost:8080/docs](http://localhost:8080/docs).

Для остановки используй `docker compose down`. Команда `docker compose down
-v` дополнительно удаляет PostgreSQL volume и все локальные данные.

## Проверки

Frontend:

```bash
cd todo-app-frontend
npm ci
npm run test
npx playwright install chromium
npm run test:e2e
npm run build
npm audit --audit-level=low
```

Backend:

```bash
cd todo-app-backend
python -m pip install -r requirements-dev.txt
python -m compileall -q app migrations
python -m pytest -q
```

## Структура проекта

- `todo-app-frontend/` — React-приложение, страницы, API-клиент и UI-тесты.
- `todo-app-backend/` — FastAPI, бизнес-логика, модели, миграции и backend-тесты.
- `docker-compose.yaml` — локальная инфраструктура и запуск сервисов.
- `vercel.json` — маршрутизация frontend и backend при развёртывании в Vercel.

## Авторизация Telegram

Telegram OIDC callback должен быть зарегистрирован у BotFather. Для локального
запуска укажи
`TELEGRAM_REDIRECT_URI=http://localhost:8080/auth/telegram/callback`; для
Vercel используется callback на основном HTTPS-домене с путём
`/api/auth/telegram/callback`. Значения redirect URI и frontend origin должны
совпадать с настройками приложения и разрешёнными URL в BotFather.
