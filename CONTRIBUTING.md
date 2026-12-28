# Contributing

Thanks for your interest. The project is a prototype, but changes are welcome.

## Working locally

Installation and start are described in the [README](README.md#installation). You need nothing extra for development: the backend reloads on changes by itself, and the frontend does so via Vite.

## Before a pull request

All checks must pass (the end-to-end tests need `npx playwright install chromium firefox webkit` once):

```powershell
cd backend
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\python manage.py makemigrations --check --dry-run
```

```powershell
cd frontend
npm run lint
npm test
npm run build
npm run test:e2e
```

`makemigrations --check` fails if you changed a model but did not create a migration.

## Rules that apply in this project

- **Prices belong to the server.** The frontend sends IDs, options and quantities, never amounts. Money is always `Decimal` in the backend.
- **No browser storage.** Never use `localStorage` or `sessionStorage` (ESLint fails the build). Tokens live in httpOnly cookies only (see [Authentication](docs/architecture.md#authentication)); UI state that must survive a reload goes through `services/browserState.ts`.
- **The backend checks permissions.** Router guards in the frontend are only a convenience. New endpoints need tests for other users (expected: 404 or 403).
- **New colors** must pass the contrast check (`frontend/src/styles/contrast.spec.ts`). Never convey information through color alone.
- **Tests describe behavior:** every bug fix gets a test that fails without the fix.
- **Comments:** see [Code comments](#code-comments).
- **UI texts** are written in German as full sentences with a verb ("Bestellung abschließen"), without exclamation marks. Every new text needs an English translation in `frontend/src/i18n/en.ts` via `$t('…')` or `t('…')`; the test `i18n.spec.ts` reports missing entries.

More about the structure: [docs/architecture.md](docs/architecture.md).

## Code comments

Comments supplement the code; they do not replace clear names. Code comments in this project are written in German.

- **Why, not what:** a rule, a limit, a workaround or a deliberate decision. A comment that only repeats what the code does is deleted or replaced by a better name.
- **Public functions, classes and modules** get a docstring or doc comment: purpose, behavior, error cases. Implementation details do not belong in it. Obvious things (`validate_email`, standard serializers) need none.
- **Fixed numbers** (timeouts, limits, intervals) get a name or a sentence about their origin, for example "matches the limit in the backend".
- **No** commented-out code blocks (Git keeps them), changelog comments ("changed on …"), divider lines or decoration.
- **TODOs** state the task and the condition, for example `TODO(#42): remove fallback once version 3.2 ships`. "TODO: improve" is not one.
- **Keep comments current:** whoever changes code checks the comment next to it. A wrong comment is worse than none.
