# RandomFood

RandomFood is a food delivery web app with a menu generator: you pick a cuisine, diet and budget, and the app puts together a complete menu from the dishes of **one** restaurant that you can order with a single click.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](LICENSE) ![Python 3.13](https://img.shields.io/badge/Python%203.13-3776AB?style=for-the-badge&logo=python&logoColor=white) ![Node 24](https://img.shields.io/badge/Node%2024-5FA04E?style=for-the-badge&logo=nodedotjs&logoColor=white) ![Status: prototype](https://img.shields.io/badge/Status:%20prototype-E53935?style=for-the-badge&logo=rocket&logoColor=white)

> **Status:** Portfolio prototype; all seven development phases are done. Restaurants, dishes and prices are made-up test data, and payments are only simulated.

## Features

- **Menu generator:** 2 to 4 courses by cuisine, vegetarian/vegan, budget per person, and excluded allergens or dishes. You can lock or swap single courses. If nothing fits the budget, the app explains why and suggests changes instead of inventing something.
- **Ordering with or without an account:** guest checkout, requested delivery time, tip, options and notes per dish, cancellation, "Order again". The server calculates all prices.
- **Restaurants:** search with suggestions, filter by cuisine, opening status, and a menu with its own search.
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
| `VITE_API_URL` | Base URL of the API (frontend) | `http://localhost:8000/api/v1` |

## Tests

Backend:

```powershell
cd backend
.\.venv\Scripts\python -m pytest
```

Frontend:

```powershell
cd frontend
npm run lint      # ESLint
npm test          # Vitest
npm run build     # type check (vue-tsc) and production build
```

End-to-end with Playwright (run `npx playwright install chromium` once):

```powershell
cd frontend
npm run test:e2e
```

The E2E tests start their own backend (port 8866, fresh database in the temp folder) and frontend (port 5288); your development data stays untouched.

Notes for development:

- The demo data comes from `frontend/src/data/mock/`. After changing it, `node scripts/export-mock-catalog.ts` (in the `frontend` folder) regenerates `backend/catalog/fixtures/demo_catalog.json`.
- `npm run screenshots` (in `frontend`) records the README screenshots again into `docs/screenshots/`.
- New UI texts need an English translation in `frontend/src/i18n/en.ts`; a test reports missing entries.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Help and support

Please report questions and bugs as an [issue](../../issues) in the repository.

## License

This project is licensed under the [MIT License](LICENSE).
