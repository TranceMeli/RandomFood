# RandomFood

RandomFood is a food delivery web app with a menu generator: you pick a cuisine, diet and budget, and the app puts together a complete menu from the dishes of **one** restaurant that you can order with a single click.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](LICENSE) ![Python 3.13](https://img.shields.io/badge/Python%203.13-3776AB?style=for-the-badge&logo=python&logoColor=white) ![Node 24](https://img.shields.io/badge/Node%2024-5FA04E?style=for-the-badge&logo=nodedotjs&logoColor=white) ![Status: prototype](https://img.shields.io/badge/Status:%20prototype-E53935?style=for-the-badge&logo=rocket&logoColor=white) [![Test dashboard](https://img.shields.io/badge/Test%20dashboard-live-2E7D32?style=for-the-badge&logo=github&logoColor=white)](https://trancemeli.github.io/RandomFood/)

> **Status:** Portfolio prototype; all seven development phases are done. Restaurants, dishes and prices are made-up test data, and payments are only simulated.

## Features

- **Menu generator:** 2 to 4 courses by cuisine, vegetarian/vegan, budget per person, and excluded allergens or dishes. You can lock or swap single courses. If nothing fits the budget, the app explains why and suggests changes instead of inventing something.
- **Ordering with or without an account:** guest checkout, requested delivery time, tip, options and notes per dish, cancellation, "Order again". The server calculates all prices.
- **Restaurants:** search with suggestions, filter by cuisine, opening status or your favorite dishes, a list or schematic map view, and a menu with its own search.
- **Clear prices and help:** every cost is itemized (no service fee), and delivered orders have a "report a problem" flow with refunds decided by the restaurant.
- **Three roles:** customers, restaurants (orders, menu, opening hours) and administrators (users, restaurants, cuisines).
- **German and English:** language switch in the page footer. Dishes and restaurant names are sample data and stay German.
- **Built to be accessible:** contrasts meet WCAG 2.2 AA (enforced by a test), keyboard operation, skip link, focus handling in dialogs.

Not included: vouchers, reviews, live map, push notifications, real payment providers.

## Screenshots

| Menu generator | Restaurant with cart |
|---|---|
| ![Menu generator with a generated three-course menu and one locked course](docs/screenshots/menu-generator.png) | ![Restaurant page with menu and mini cart](docs/screenshots/restaurant.png) |

| Home | Order tracking |
|---|---|
| ![Home page with cuisines and menu suggestions](docs/screenshots/home.png) | ![Order confirmation with status timeline](docs/screenshots/order-tracking.png) |

| Restaurant dashboard | Mobile |
|---|---|
| ![Restaurant dashboard with an incoming order](docs/screenshots/dashboard.png) | <img src="docs/screenshots/mobile.png" alt="Menu generator on a phone" width="260"> |

The screenshots show the English UI with the demo data (`npm run screenshots` in `frontend` records them again).

## Tech stack

**Frontend**

![Vue.js 3](https://img.shields.io/badge/Vue.js%203-4FC08D?style=for-the-badge&logo=vuedotjs&logoColor=white) ![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white) ![Vite](https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white) ![Pinia](https://img.shields.io/badge/Pinia-FFD859?style=for-the-badge&logo=pinia&logoColor=black) ![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white) ![Axios](https://img.shields.io/badge/Axios-5A29E4?style=for-the-badge&logo=axios&logoColor=white) ![Lucide](https://img.shields.io/badge/Lucide-F56565?style=for-the-badge&logo=lucide&logoColor=white)

**Backend**

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white) ![Django](https://img.shields.io/badge/Django-092E20?style=for-the-badge&logo=django&logoColor=white) ![Django REST Framework](https://img.shields.io/badge/Django%20REST%20Framework-A30000?style=for-the-badge&logo=django&logoColor=white) ![JWT](https://img.shields.io/badge/JWT-000000?style=for-the-badge&logo=jsonwebtokens&logoColor=white) ![OpenAPI](https://img.shields.io/badge/OpenAPI-85EA2D?style=for-the-badge&logo=swagger&logoColor=black) ![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)

**Testing and tooling**

![Playwright](https://img.shields.io/badge/Playwright-2EAD33?style=for-the-badge&logo=googlechrome&logoColor=white) ![Vitest](https://img.shields.io/badge/Vitest-6E9F18?style=for-the-badge&logo=vitest&logoColor=white) ![pytest](https://img.shields.io/badge/pytest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white) ![ESLint](https://img.shields.io/badge/ESLint-4B32C3?style=for-the-badge&logo=eslint&logoColor=white) ![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)

## Requirements

Tested on Windows 11 with PowerShell:

- Python 3.13
- Node.js 24 with npm
- Optional: Docker Desktop (the Docker configuration is written but has not been run in a real Docker environment yet)

No external services or database servers are needed; data is stored in a SQLite file.

## Installation

In the project folder:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py seed_demo
```

```powershell
cd frontend
npm install
```

`seed_demo` creates the test data and two demo accounts (see [Configuration](#configuration) for the password).

## Quick start

Backend (first terminal):

```powershell
cd backend
.\.venv\Scripts\python manage.py runserver
```

Frontend (second terminal):

```powershell
cd frontend
npm run dev
```

The app is then available at <http://localhost:5173> and the API documentation (Swagger) at <http://localhost:8000/api/docs/>.

Or start both with one command. It picks free ports on its own, so it never collides with other local apps, and opens the browser:

```powershell
backend\.venv\Scripts\python scripts\start_app.py
```

On Windows, `scripts\make_desktop_icon.py` creates an `RF` shortcut on the desktop that runs this launcher.

You can sign in with these demo accounts:

| Username | Role | Password |
|---|---|---|
| `demo-kunde` | Customer | `demo-pass-1234` |
| `demo-restaurant` | Restaurant (owner of "Bella Italia") | `demo-pass-1234` |

Create an administrator with `manage.py createsuperuser` and set the user's role to `admin` (for example in the Django admin at <http://localhost:8000/admin/>).

If port 8000 is already in use, start the backend on another port and tell the frontend about it:

```powershell
cd backend
.\.venv\Scripts\python manage.py runserver 8765
```

```powershell
cd frontend
$env:VITE_API_URL = "http://localhost:8765/api/v1"; npm run dev
```

With Docker instead of the two terminals: `Copy-Item .env.example .env`, then `docker compose up --build`.

## Usage

In the app: open the menu generator, choose a cuisine and budget, click "Generate menu", lock or swap a course, and add the menu to the cart. You can order without an account.

The same logic is available as an API (here with the backend on port 8000):

```powershell
curl.exe -X POST http://localhost:8000/api/v1/menu-generator/generate/ `
  -H "Content-Type: application/json" `
  -d '{\"settings\":{\"cuisine\":\"italian\",\"diet\":\"all\",\"course_count\":3,\"max_budget\":\"35\",\"excluded_allergens\":[],\"excluded_dishes\":[]},\"menu\":null}'
```

The response contains the restaurant, the courses with full dish data, the total price (`total`) and notes (`issues`). If nothing fits the budget, the API answers with status 422, an explanation and suggestions.

More documentation:

- [API overview](docs/api.md): all endpoints with access rules
- [Architecture and decisions](docs/architecture.md): structure, security, reasoning
- [Design and accessibility](docs/design.md): colors, typography, interaction

## Configuration

The backend reads environment variables; example values are in [`.env.example`](.env.example). Secrets do not belong in the repository.

| Variable | Description | Default |
|---|---|---|
| `DJANGO_DEBUG` | Debug mode. Without it, `DJANGO_SECRET_KEY` is required | `true` |
| `DJANGO_SECRET_KEY` | Secret key; an insecure development value exists only in debug mode | – |
| `DJANGO_ALLOWED_HOSTS` | Allowed host names, comma-separated | `localhost,127.0.0.1,backend` |
| `CORS_ALLOWED_ORIGINS` | Allowed frontend addresses, comma-separated. If the frontend does not run on port 5173, it must be listed here | `http://localhost:5173,http://127.0.0.1:5173` |
| `DATA_DIR` | Folder for the SQLite file | `backend/data` |
| `MEDIA_DIR` | Folder for uploads | `<DATA_DIR>/media` |
| `SEED_DEMO` | Load demo data when the Docker container starts | `true` in `.env.example` |
| `DEMO_PASSWORD` | Password of the demo accounts (only with `DJANGO_DEBUG=true`) | `demo-pass-1234` |
| `VITE_API_URL` | Base URL of the API (frontend). Use `localhost` for app and API alike, otherwise the browser does not send the session cookies | `http://localhost:8000/api/v1` |
| `AUTH_COOKIE_SECURE` | Send the session cookies only over HTTPS | `true` unless `DJANGO_DEBUG=true` |
| `AUTH_COOKIE_SAMESITE` | SameSite attribute of the session cookies | `Lax` |
| `AUTH_COOKIE_DOMAIN` | Cookie domain when app and API live on subdomains (e.g. `.example.com`) | – (host of the API) |
| `DJANGO_E2E_MODE` | Only with `DJANGO_DEBUG=true`: fast password hashing and relaxed rate limits for the automated browser tests. Never set in production | `false` |

## Tests

The tests follow a pyramid: many fast unit tests, a medium number of integration tests against the API and database, and few end-to-end tests for the critical user flows.

| Level | What it checks | Where | Command |
|---|---|---|---|
| Unit (frontend) | Utilities, stores, API client (CSRF header, session refresh), mapping, i18n, contrast | `frontend/src/**/*.spec.ts` | `npm test` |
| Unit and integration (backend) | Price calculation, generator, status rules, every endpoint against a test database, permissions | `backend/*/tests/` | `python -m pytest` |
| Security | Login required (401), roles (403), httpOnly cookies, CSRF protection, token rotation and logout, tampered/expired tokens, no leaked internals, rate limits, hostile input | `backend/accounts/tests/test_cookie_auth.py`, `backend/config/tests/test_security.py`, `test_input_validation.py` | `python -m pytest` |
| API contract and performance | OpenAPI schema is valid, query counts do not grow with the data (no N+1) | `backend/config/tests/` | `python -m pytest` |
| End-to-end | Guest and account checkout, roles, menu management, language, errors | `frontend/e2e/*.e2e.ts` | `npm run test:e2e` |
| Accessibility | axe (WCAG 2.2 A/AA) on all main pages, keyboard operation, focus handling | `frontend/e2e/accessibility.e2e.ts` | `npm run test:e2e` |
| Cross-browser and mobile | Core flows in Firefox and WebKit, layout on a phone (Pixel 7) | Playwright projects | `npm run test:e2e` |

Backend:

```powershell
cd backend
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\python manage.py makemigrations --check --dry-run
```

Frontend:

```powershell
cd frontend
npm run lint      # ESLint
npm test          # Vitest
npm run build     # type check (vue-tsc) and production build
```

End-to-end with Playwright (run `npx playwright install chromium firefox webkit` once):

```powershell
cd frontend
npm run test:e2e                          # all browsers
npx playwright test --project=desktop     # Chromium only (fastest)
```

The E2E tests start their own backend (port 8866, fresh database in the temp folder) and frontend (port 5288); your development data stays untouched.

### Test dashboard

**Live:** the latest results are published at <https://trancemeli.github.io/RandomFood/>.

One command runs everything and builds a single HTML page from the results:

```powershell
python scripts/test_dashboard.py            # quality gates, backend, frontend and all browsers (several minutes)
python scripts/test_dashboard.py --skip e2e # without the slow browser tests
python scripts/test_dashboard.py --open     # open the page afterwards
```

The page is `test-report/index.html` (not committed). It shows the overall result, the test pyramid by layer (unit, integration, security, API contract, performance, end-to-end, accessibility), the quality gates (lint, types, build, migrations, dependency audit), the browser matrix, failures with their messages, the slowest tests, a searchable list of every test, and a trend over the last runs (`test-report/history.json`). In CI the workflow `test-dashboard.yml` runs everything on every push to `main` (and weekly or manually), publishes the page on **GitHub Pages** at <https://trancemeli.github.io/RandomFood/> and keeps the raw reports as a downloadable artifact. The trend carries over between runs because each run starts from the `history.json` of the last published page. To enable it once, set **Settings → Pages → Source** to *GitHub Actions*.

Automated accessibility checks find only part of the problems; operation with a screen reader still has to be checked by hand.

The CI workflow (`.github/workflows/ci.yml`) runs all of this on every push and pull request, plus `pip-audit` and `npm audit` for known vulnerabilities in the dependencies.

Notes for development:

- The demo data comes from `frontend/src/data/mock/`. After changing it, `node scripts/export-mock-catalog.ts` (in the `frontend` folder) regenerates `backend/catalog/fixtures/demo_catalog.json`.
- `npm run screenshots` (in `frontend`) records the README screenshots again into `docs/screenshots/`.
- New UI texts need an English translation in `frontend/src/i18n/en.ts`; a test reports missing entries.
- Every bug fix gets a test that fails without the fix.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Help and support

Please report questions and bugs as an [issue](../../issues) in the repository.

## License

This project is licensed under the [MIT License](LICENSE).
