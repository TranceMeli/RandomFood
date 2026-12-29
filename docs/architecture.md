# Architecture and decisions

## Overview

```text
Browser (Vue 3, Pinia, Axios)
        │  JSON over /api/v1/
        ▼
Django backend (modular monolith, Django REST Framework)
        │
        ▼
SQLite file in DATA_DIR (PostgreSQL possible later)
```

The backend consists of one Django app per domain:

| App | Responsibility |
|---|---|
| `accounts` | Users with roles, addresses, registration, sign-in |
| `catalog` | Cuisines, courses, dishes, allergens, option groups |
| `restaurants` | Restaurants, opening hours, opening status |
| `menu_generator` | Selection algorithm, saved menus |
| `orders` | Price calculation, orders, payment, status |
| `favorites` | Favorites |
| `management` | Administration for restaurants and administrators, statistics |

Business logic lives in `services/` modules, not in views or serializers. The menu generator (`menu_generator/services/generator.py`) works on plain data classes and knows neither Django requests nor the UI.

## Core decisions

- **Custom user model from the start** (`accounts.User` with `role`), because it is hard to change after the first migration.
- **Configuration through environment variables.** Without `DJANGO_SECRET_KEY`, Django starts only in debug mode.
- **Public IDs:** restaurants and cuisines are addressed by `slug` in the API, dishes by numeric ID. The frontend converts monetary amounts to numbers only for display.
- **Central API layer** in the frontend (`frontend/src/services/api.ts`): CSRF header and a single session refresh on 401 in one place.
- **Sign-in with httpOnly cookies, no tokens in the browser storage** (see [Authentication](#authentication)).

## Authentication

Sign-in uses JWTs, but the browser never handles them: the backend sets them as **httpOnly cookies** (`accounts/cookies.py`), so a script injected via XSS cannot read or steal them, unlike tokens in `localStorage`.

| Cookie | Content | Flags | Sent to |
|---|---|---|---|
| `rf_access` | access token (30 min) | HttpOnly, SameSite=Lax, Secure outside debug | `/api/` |
| `rf_refresh` | refresh token (7 days) | HttpOnly, SameSite=Lax, Secure outside debug | `/api/v1/auth/` only |
| `rf_session` | the value `1`, no secret | readable, same lifetime | everywhere; tells the frontend whether a session exists |

- **CSRF:** the browser attaches cookies by itself, so every changing request (POST, PATCH, DELETE) must carry a CSRF token in the `X-CSRFToken` header. `GET /auth/csrf/` issues it; the frontend keeps it in memory only. Django also checks the `Origin` header against `CSRF_TRUSTED_ORIGINS` (the same list as the CORS origins). Requests with an `Authorization: Bearer` header (API clients) need no CSRF token, because browsers never add that header themselves.
- **Refresh and logout:** refresh tokens rotate; a used or logged-out token is blacklisted (`token_blacklist`), so a copied token stops working. Logging out clears all cookies.
- **Brute force:** `POST /auth/token/` is limited to 10 attempts per minute and IP, and the error message does not reveal whether an account exists.
- **Same site:** SameSite cookies are only sent when app and API share the same site (same registrable domain; ports do not matter). Use `localhost` for both in development, not `127.0.0.1` for one of them. For subdomains (`app.example.com`, `api.example.com`) set `AUTH_COOKIE_DOMAIN=.example.com`.
- **No browser storage at all:** the frontend uses neither `localStorage` nor `sessionStorage` (an ESLint rule enforces it). The cart, delivery address, guest favorites and guest order access keys live in the Django session (`accounts/browser_state.py`, `PUT/GET session/state/`). The browser only holds the httpOnly `sessionid` cookie, and the state is size-limited and validated. The language is a plain `rf_lang` cookie, and the dashboard sound toggle is kept in memory only. The one exception is Vue Router's scroll position in `sessionStorage`, which holds no user data.

## Prices and orders

- The client sends only dish IDs, options, notes and quantities. `orders/services/pricing.py` calculates all amounts with `Decimal` from the database, checks availability, the single-restaurant rule, options, minimum order value and opening hours, and runs inside the order transaction.
- **Payment:** a simulated provider behind `get_gateway().charge(...)`. Card and PayPal count as paid immediately; cash is booked on "Delivered". If the provider declines, everything is rolled back and no half-finished order remains. Payment data is never collected.
- **Snapshots:** items, delivery data and restaurant name are captured when the order is placed. Later changes to the catalog or profile do not change existing orders, and deleted dishes leave them untouched.
- **Cart in the session:** the cart is kept in the server session (guests too) and priced by the server via `cart/quote/` on every change. There is no cart data model; carts do not follow a user across devices. The frontend loads the state once at startup and saves changes debounced, and immediately (`fetch` with `keepalive`) when the page is left.
- **Duplicate orders:** every checkout attempt has an `idempotency_key`; a double click or retry returns the same order.
- **Status flow:** see the [API overview](api.md#status-changes). Every change is logged as an `OrderStatusEvent`. The frontend polls the status every 15 seconds, without WebSockets.

- **Problems and refunds:** after delivery the customer (or the guest with the link) can report one problem per order for 7 days (`IssueReport`, rules in `orders/services/issues.py`). The restaurant of the order or an admin approves a refund, at most the order value and by default the sum of the reported items, or rejects it with a reason. Nobody decides on their own report. Money is only booked (payment status `refunded` for a full refund) because the payment provider is simulated.
- **Price transparency:** the cart, mini cart and checkout share `PriceBreakdown.vue`: every position is listed, "service fee: none" is explicit, and the total shown is the amount that is paid (the server prices the order from the same rules).

### Guest checkout

Ordering works without an account. Every order has a secret `access_token` (24 random characters, compared with `hmac.compare_digest`). Whoever knows it (`/orders/RF-…?token=…`) can see and cancel exactly that order while it is pending.

- Guest orders never appear in a list, and the token is issued only when the order is created.
- They are rate-limited more strictly (20 per hour per IP) because no account slows down abuse.
- After registration or sign-in, `claim` assigns the order to the account; the link is then worthless.

### Opening status and requested time

`restaurants/services.py` derives "Open until 22:00" or "Closed · Tomorrow from 11:00" from the opening hours. If the restaurant is closed, the server rejects immediate orders. A requested time must be at least the delivery time plus 20 minutes of lead time away (at least 20 minutes), at most 7 days ahead, and within opening hours. The backend time zone is `Europe/Berlin`; the frontend converts requested times to the browser's time zone.

### Option groups

A dish has `OptionGroup`s (required or optional, single or multiple choice) with `ProductOption`s as surcharges. The server enforces the minimum and maximum count. Menus from the generator contain dishes with their default option; management enforces that it costs nothing. The generator does not suggest dishes whose required group has no default option.

## Menu generator

The API is stateless: the client sends the settings and the current menu; the server resolves every dish against the database, rejects foreign, wrong or unavailable dishes, and re-checks budget and compatibility on every change.

The algorithm enumerates all combinations within the budget and picks one at random. That makes "there is no solution" a real statement and not bad luck with the dice. When rerolling, locked courses and the restaurant are kept. Saved menus (`GeneratedMenu`, `GeneratedMenuItem`, `SavedMenu`) contain name and price snapshots; prices come from the database, never from the client.

The four courses are fixed (starter, soup, main course, dessert) because the generator knows them. Administrators can only rename and reorder them.

## Allergens

`MenuItem.allergen_info_complete` marks verified information. If it is `false`, the UI shows "Allergen information incomplete" instead of "no allergens", and the generator does not suggest such dishes once allergens are excluded. The app never claims that a dish is allergen-free.

## Permissions and management

Access is controlled through querysets (`management/permissions.py`, `owned_restaurants(user)`):

- Restaurant owners see and change only their restaurants and their dishes, administrators everything, everyone else gets 403. Objects of others return 404 instead of 403.
- Owners can change operating data but cannot assign owners or cuisines (those fields are read-only for them).
- Only administrators change roles, and not their own. Users are blocked, not deleted.
- Restaurants with orders and cuisines assigned to restaurants cannot be deleted (409); restaurants are deactivated instead.
- Router guards in the frontend (`/account/*`, `/restaurant`, `/admin/*`) only save an empty page. The actual protection lives in the backend.

## Map

Restaurants have optional `latitude`/`longitude`. The restaurant list can switch to a **schematic map** (`RestaurantMap.vue`, `?view=map`): pins keep their distances (`utils/mapProjection.ts`), but there are no streets and no map tiles, so no third-party server learns where a user looks. Every pin is a link and has an accessible name; restaurants without coordinates stay in the list below the map.

## Frontend

- **Structure:** `views/` (pages), `components/` (by area), `stores/` (Pinia: auth, cart, generator, favorites, orders, delivery address), `services/` (API calls), `utils/` (pure functions).
- **Catalog:** `data/catalog.ts` loads cuisines, restaurants and dishes once as reactive state; after changes in the dashboard it is reloaded in the background.
- **Shared dashboard building blocks:** `OrdersPanel` (customer, restaurant, admin), `MenuEditor`, `RestaurantSettingsForm`, `RestaurantWorkspace`.
- **Favorites:** guests store them locally, signed-in users on the server; local favorites are adopted at sign-in.
- **Mobile:** tab bar and fixed cart bar below 768 px, cart next to the menu from 1024 px.

## Internationalization

The UI is available in German and English without an additional library (`frontend/src/i18n/`):

- The German original text is also the key: `$t('Zur Kasse')` in templates, `t('…')` in scripts. For English, `en.ts` looks the text up; if an entry is missing, the German text stays. Placeholders are written in curly braces (`{name}`).
- The language is a reactive value: switching it updates all texts, prices (`€12.90` instead of `12,90 €`) and dates immediately. It is stored in the `rf_lang` cookie; without one, the browser language applies.
- The backend returns German messages. The frontend translates them using fixed texts and patterns with numbers and names (`serverMessages.ts`); unknown messages stay German. The reason: messages originate in many places in the backend, and server-side translation would need GNU gettext in the build.
- Catalog data (dishes, descriptions, restaurant names) stays German because it is test data. Cuisine names, courses, allergens and statuses are translated.
- A test (`i18n.spec.ts`) checks that every text used in the code, every fixed label and every translation exists with the same placeholders.

## Demo data

`frontend/src/data/mock/` is the source of the demo data and serves the frontend tests. `frontend/scripts/export-mock-catalog.ts` writes it to `backend/catalog/fixtures/demo_catalog.json`, from which `seed_demo` fills the database. The command is repeatable and creates no duplicates.

## Deliberately not implemented

Vouchers, service fees (the app promises there are none), reviews (`Review`), live map with driver (the map shows restaurant locations only), push notifications, delivery zones, Apple Pay and Google Pay, and a dark mode. A dark mode should later get its own palette rather than being produced by inverting colors.
