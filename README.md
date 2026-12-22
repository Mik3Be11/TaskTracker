# TaskTracker

TaskTracker — приложение для личного и командного управления задачами. У пользователя может быть несколько рабочих пространств: личное и групповые. Доступ к данным и действиям определяется ролью участника на backend.

## Возможности

- Вход и регистрация через Telegram OpenID Connect.
- Личные и групповые рабочие пространства с переключением между ними.
- Роли `owner`, `manager` и `member`.
- Приглашения в команду по одноразовым ссылкам с ограниченным сроком действия.
- Управление участниками, ролями и владением группой.
- Задачи с описанием, приоритетом, сроком, категорией и исполнителем.
- Поиск, фильтры и постраничная загрузка задач.
- Изолированный Redis-кэш для каждого рабочего пространства.

## Технологии

| Часть | Технологии |
|---|---|
| Frontend | React 19, Create React App, Axios |
| Backend | Python 3.12, FastAPI, Pydantic 2 |
| ORM / migrations | SQLAlchemy 2, Alembic |
| Database | PostgreSQL |
| Cache | Redis локально, Upstash Redis REST в production, graceful degradation при недоступности |
| Authentication | Telegram OIDC, Authlib, HttpOnly session cookie |
| Hosting | Vercel Services |

## Локальный запуск

### Требования

- Docker Desktop с Docker Compose.
- Telegram OAuth application credentials для проверки авторизации.
- Git — для получения проекта.

### 1. Подготовить окружение

В PowerShell из корня проекта:

```powershell
Copy-Item .env.example .env
```

Заполни в `.env`:

- `POSTGRES_PASSWORD` — локальный пароль PostgreSQL.
- `DATABASE_URL` — строка подключения к сервису `db` в Docker Compose. Для psycopg 3 используй схему `postgresql+psycopg://`.
- `TELEGRAM_CLIENT_ID` и `TELEGRAM_CLIENT_SECRET` — credentials Telegram OIDC.
- `OIDC_SESSION_SECRET` — случайный секрет для временной OAuth-сессии. Сгенерировать можно командой:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Локальные значения по умолчанию в шаблоне направляют frontend на `http://localhost:3000`, backend — на `http://localhost:8080`, PostgreSQL и Redis — на соответствующие Docker-сервисы.

### 2. Запустить инфраструктуру

```powershell
docker compose up -d db redis
```

### 3. Применить миграции

```powershell
docker compose run --rm backend alembic upgrade head
```

Миграции не выполняются автоматически при запуске приложения: это позволяет управлять изменениями схемы отдельно от запуска API. Для выполнения Alembic достаточно настроить `DATABASE_URL`; Telegram OAuth и сессионные секреты для миграций не требуются.

**Перенос старых записей.** Если в существующей базе есть задачи или категории, у которых ещё нет `workspace_id`, миграция потребует `LEGACY_DATA_OWNER_TELEGRAM_SUB`. Укажи Telegram subject конкретного пользователя, которому должны принадлежать старые данные. Не назначай владельца автоматически по принципу «первый вошедший пользователь». Если старых записей нет, переменная не требуется.

### 4. Запустить приложение

```powershell
docker compose up -d --build backend frontend
```

Адреса локального приложения:

| Сервис | Адрес |
|---|---|
| Frontend | http://localhost:3000 |
| Backend liveness | http://localhost:8080/health |\n| Backend readiness | http://localhost:8080/health/ready |
| Swagger | http://localhost:8080/docs |
| OpenAPI | http://localhost:8080/openapi.json |

Для остановки:

```powershell
docker compose down
```

Данные PostgreSQL хранятся в Docker volume. `docker compose down -v` удаляет volume и все данные в нём.

## Архитектура backend

HTTP-запрос проходит через Router → Service → Repository. Router получает пользователя и выбранное рабочее пространство через FastAPI dependencies. Service применяет бизнес-правила и проверяет роли. Repository выполняет запросы SQLAlchemy.

Каждый запрос к задачам и категориям ограничивается `workspace_id`. Сам по себе переданный клиентом ID пространства не даёт доступ: backend проверяет запись пользователя в `workspace_members`.

Сессионный токен хранится в браузере только в HttpOnly cookie. В базе данных сохраняется его SHA-256-хеш. OAuth state хранится отдельно во временной подписанной cookie.

## Основные API-маршруты

| Ресурс | Маршруты |
|---|---|
| Профиль | `GET /auth/me`, `PATCH /auth/me`, `POST /auth/logout` |
| Telegram OAuth | `GET /auth/telegram/login`, `GET /auth/telegram/callback` |
| Задачи | `GET /tasks`, `GET /tasks/summary`, `POST /tasks`, `PATCH /tasks/{id}`, `DELETE /tasks/{id}` |
| Категории | `GET /categories`, `POST /categories`, `PATCH /categories/{id}`, `DELETE /categories/{id}` |
| Пространства | `GET /workspaces`, `POST /workspaces`, `PATCH /workspaces/current`, `DELETE /workspaces/current` |
| Участники | `GET /workspaces/members`, `PATCH /workspaces/members/{user_id}`, `DELETE /workspaces/members/{user_id}` |
| Команда | `POST /workspaces/leave`, `POST /workspaces/transfer-ownership` |
| Приглашения | `POST /invitations`, `GET /invitations`, `DELETE /invitations/{id}`, `POST /invitations/accept` |

Для запросов к пространственно-зависимым ресурсам frontend передаёт `X-Workspace-ID`. Если заголовок отсутствует, backend использует личное пространство пользователя.

## Развёртывание на Vercel

Проект использует два Vercel Services в одном deployment: React frontend и FastAPI backend. Маршрут `/api/*` направляется в backend, остальные запросы — во frontend. Vercel Services находится в Beta.

Для production требуются:

- PostgreSQL — например, Neon через Vercel Marketplace.
- Redis для кэширования — Upstash Redis через Vercel Marketplace. Для production-профиля проекта Redis подключается как отдельный инфраструктурный сервис; при временной недоступности кэша backend продолжает обслуживать запросы через PostgreSQL.
- Telegram OIDC client ID и secret.
- Уникальный `OIDC_SESSION_SECRET`.
- `FRONTEND_URL` — основной адрес приложения.
- `TELEGRAM_REDIRECT_URI` — `https://<домен>/api/auth/telegram/callback`.
- `API_ROOT_PATH=/api`.
- `SESSION_COOKIE_SECURE=true`.
- `CORS_ALLOWED_ORIGINS` — точные адреса разрешённых frontend.

Для Neon runtime использует pooled connection string: `DATABASE_URL` или созданную Vercel-интеграцией `STORAGE_DATABASE_URL`. Alembic использует direct connection string: `DATABASE_URL_UNPOOLED` или `STORAGE_DATABASE_URL_UNPOOLED`; `MIGRATIONS_DATABASE_URL` имеет приоритет для явного переопределения. Для Upstash приложение использует REST URL и token (`UPSTASH_REDIS_REST_URL` / `UPSTASH_REDIS_REST_TOKEN`, а также варианты с префиксом `STORAGE_`); локальный Docker Redis остаётся доступен через `REDIS_URL`.

Миграции запускаются отдельно после подключения базы данных. Если в базе есть старые записи без рабочего пространства, сначала назначь их владельца через `LEGACY_DATA_OWNER_TELEGRAM_SUB`.

## Кэширование

Redis используется как кэш, PostgreSQL остаётся источником истины. В production для Redis подключается Upstash через Vercel Marketplace. Backend использует REST-клиент Upstash, подходящий для serverless runtime. Ключи разделяются по окружению и Git-ветке, а внутри каждого окружения — по `workspace_id`, поэтому Preview и Production не используют общие записи кэша даже при одном Redis database. При временной недоступности Redis чтение и изменение данных продолжают работать через PostgreSQL; ошибки операций кэша записываются в лог, но не прерывают основной запрос.


## Automated checks

GitHub Actions runs Python compilation, applies the Alembic chain to an ephemeral PostgreSQL instance, verifies the legacy-data workspace backfill, runs service-level tests, and builds the React frontend for pushes to `wip/telegram-oidc` and `main` and pull requests into `main`.

To run backend checks locally:

```powershell
cd todo-app-backend
python -m pip install -r requirements-dev.txt
python -m compileall -q app migrations
python -m pytest -q
```

To build the frontend locally:

```powershell
cd todo-app-frontend
npm ci
npm run build
```


## Vercel production setup

The Vercel project uses two services from the repository root: the React frontend in `todo-app-frontend` and the FastAPI backend in `todo-app-backend`. Public API requests use the `/api` prefix; Vercel rewrites that prefix to the backend service.

The current project domain is `https://tasktracker-fawn-pi.vercel.app`. The Telegram OIDC application must allow this callback URL:

```text
https://tasktracker-fawn-pi.vercel.app/api/auth/telegram/callback
```

Required Vercel environment variables:

| Variable | Purpose |
|---|---|
| `DATABASE_URL` or `STORAGE_DATABASE_URL` | PostgreSQL pooled connection string; Neon Vercel integration uses the `STORAGE_` prefix |
| `DATABASE_URL_UNPOOLED` or `STORAGE_DATABASE_URL_UNPOOLED` | Direct PostgreSQL connection for Alembic migrations |
| `UPSTASH_REDIS_REST_URL` | Upstash Redis REST endpoint |
| `UPSTASH_REDIS_REST_TOKEN` | Sensitive Upstash Redis REST token |
| `TELEGRAM_CLIENT_ID` | Telegram OpenID Connect client ID |
| `TELEGRAM_CLIENT_SECRET` | Telegram OpenID Connect client secret; store as a sensitive variable |
| `TELEGRAM_REDIRECT_URI` | The callback URL shown above |
| `FRONTEND_URL` | `https://tasktracker-fawn-pi.vercel.app` |
| `OIDC_SESSION_SECRET` | Server-side signing key; keep as a sensitive variable |
| `API_ROOT_PATH` | `/api` |
| `CORS_ALLOWED_ORIGINS` | `https://tasktracker-fawn-pi.vercel.app` |
| `SESSION_COOKIE_SECURE` | `true` |

Upstash Redis is part of the production infrastructure and is used as the application cache. The backend accepts `UPSTASH_REDIS_REST_URL` / `UPSTASH_REDIS_REST_TOKEN`, Vercel's `STORAGE_`-prefixed equivalents, and legacy `KV_REST_API_` aliases. The Redis client communicates over HTTPS/REST rather than holding TCP connections in serverless functions. If the Redis service is temporarily unavailable, cache reads fall back to PostgreSQL and cache write failures do not interrupt the primary operation.

Before the first production release, apply database migrations once with the production `DATABASE_URL`:

```bash
cd todo-app-backend
python -m pip install -r requirements.txt
python -m alembic upgrade head
```

Do not run production migrations from Preview deployments. The CI workflow verifies the complete migration chain and the legacy workspace backfill against a disposable PostgreSQL instance.

The production branch in Vercel is `main`; `wip/telegram-oidc` is the development/Preview branch. Merge the development branch into `main` only after the production database and Telegram OIDC credentials are configured.
