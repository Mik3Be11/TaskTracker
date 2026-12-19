# Frontend

Пользовательский интерфейс TaskTracker на React.

## Требования

- Node.js 22
- npm
- Запущенный backend

## Запуск

Сначала из корневой папки проекта запусти PostgreSQL, Redis и backend:

```bash
docker compose up -d db redis backend
```

Затем перейди в папку frontend:

```bash
cd todo-app-frontend
npm ci
npm start
```

Приложение будет доступно по адресу http://localhost:3000.

Frontend отправляет запросы на `http://localhost:8080`.

Для запуска всех сервисов вместе используй инструкцию в корневом README.