# Repository guidance

## Product invariants

- TaskTracker is a customer-facing personal and team task app, not an admin console.
- Preserve task, category, workspace, invitation and role behaviour.
- The backend is the source of truth for workspace membership and authorization.
- A client-provided X-Workspace-ID never grants access by itself.
- PostgreSQL is the source of truth; Redis is a cache.

## Frontend

- React files containing JSX use .jsx; ordinary JavaScript modules use .js.
- Use the existing Phosphor icon mapping in src/components/Icon.jsx.
- Follow DESIGN.md; do not add decorative components without a product purpose.
- Keep API calls in the existing Axios client and send the configured CSRF request header.
- Do not introduce a second component framework without a concrete need.

## Backend and security

- Keep authorization checks in FastAPI dependencies/services, not only in the UI.
- Preserve workspace scoping for every task/category operation.
- Keep session tokens hashed in the database; never log raw session or invitation tokens.
- Mutating browser requests require X-Requested-With: XMLHttpRequest and an allowed Origin/Referer where present.
- Do not weaken CORS, CSRF, cookie or security-header settings to make a test pass.
- Never run destructive tests against Production or use real user data in automated tests.

## Validation commands

Frontend:

- cd todo-app-frontend && npm ci
- npm run test
- npm run test:e2e
- npm run build
- npm audit --audit-level¶»§q«^