# API overview

All paths are under `/api/v1/`. An interactive version with examples and schemas is served by Swagger at `/api/docs/`, and the OpenAPI schema at `/api/schema/`.

Monetary amounts in responses are strings with two decimal places (`"10.90"`), so floating-point numbers cannot distort anything.

**Access:** *public* = no sign-in needed, *signed in* = httpOnly session cookie set by `POST auth/token/` (browser) or a JWT in the `Authorization: Bearer …` header (API clients). Changing requests that rely on the cookie also need the header `X-CSRFToken` with the token from `GET auth/csrf/`. Objects of other users return 404 so their existence is not revealed; a missing role returns 403.

## Catalog and search

| Endpoint | Access | Purpose |
|---|---|---|
| `GET cuisines/`, `allergens/` | public | Reference data |
| `GET restaurants/`, `restaurants/{slug}/` | public | Filters `cuisine`, `q` (name, cuisine, dish), `ordering=rating\|eta\|fee`; includes `status` (opening status), `phone` and `latitude`/`longitude` (for the map, `null` if unknown) |
| `GET menu-items/` | public | Filters `restaurant`, `course`, `diet`, `available`, `popular`; includes `option_groups` |

## Account

| Endpoint | Access | Purpose |
|---|---|---|
| `POST auth/register/` | public | Registration (always the customer role) |
| `POST auth/token/` | public | Sign in with username or email; sets the cookies and returns the profile, never the tokens. Limited to 10 attempts per minute |
| `POST auth/token/refresh/` | cookie or body `refresh` | Renews both tokens (rotation); a used token is blacklisted |
| `POST auth/logout/` | public | Clears the cookies and blocks the refresh token (204) |
| `GET auth/csrf/` | public | Returns `csrfToken` for the `X-CSRFToken` header and sets the CSRF cookie |
| `GET/PUT session/state/` | public | Per-browser session state: `cart`, `address`, `favorites`, `guestOrders` (all optional, size-limited; `PUT` replaces only the fields sent and needs `X-CSRFToken`) |
| `GET/PATCH auth/me/` | signed in | Own profile (role cannot be changed) |
| `addresses/` (CRUD) | signed in | Own addresses |
| `GET/POST favorites/`, `DELETE favorites/{id}/`, `POST favorites/sync/` | signed in | Favorites; `sync` adopts local favorites at sign-in |

## Menu generator

| Endpoint | Access | Purpose |
|---|---|---|
| `POST menu-generator/generate/` | public | New menu; with `menu` in the body, locked courses are kept. 422 with an explanation and suggestions if nothing fits |
| `POST menu-generator/swap/` | public | Swaps exactly one course |
| `POST menu-generator/validate/` | public | Re-checks a menu (budget, diet, allergens, availability) |
| `GET menu-generator/suggestions/` | public | Random menus from different restaurants |
| `saved-menus/` (list, create, delete) | signed in | Saved menus |

The generator endpoints are limited to 120 requests per minute.

## Cart and orders

| Endpoint | Access | Purpose |
|---|---|---|
| `POST cart/quote/` | public | Calculates a cart: prices, options, delivery fee, tip, availability, minimum order value, opening status, requested time. Problems are listed in `issues`; the request does not fail |
| `POST orders/` | public (guest) or signed in | Places an order, idempotent via `idempotency_key`. Guests receive `access_token` once. 400 for an invalid cart, 409 for unavailable items, 402 for a declined payment |
| `GET orders/` | signed in | Own orders; restaurant users additionally those of their restaurants, admins all. Filters `scope=mine\|restaurant`, `status`, `restaurant` never widen the allowed set |
| `GET orders/{nr}/` | signed in or `?token=` | One order. Guests open exactly theirs with the token |
| `POST orders/{nr}/status/` | signed in or `?token=` | Status change by role (see below) |
| `POST orders/{nr}/issue/` | the customer, or a guest with `?token=` | Reports a problem with a **delivered** order (`reason`, optional `items` and `message`). Once per order and within 7 days; 409 otherwise, 403 for anyone but the customer |
| `POST orders/{nr}/issue/resolve/` | restaurant of the order, admin | Decides on the report: `decision` `approve` (refund, defaults to the reported items, never above the order value) or `reject` (with `note`). The customer cannot decide on their own report |
| `POST orders/{nr}/claim/?token=` | signed in | Assigns a guest order to the own account |

A cart line never contains a price:

```json
{
  "lines": [
    { "type": "dish", "dish": 6, "options": ["gross-32-cm", "extra-cheese"], "quantity": 2, "note": "ohne Basilikum" },
    { "type": "menu", "dishes": [3, 14, 21], "quantity": 1 }
  ],
  "tip": "2.00",
  "scheduled_for": "2026-11-21T11:00:00+01:00"
}
```

### Status changes

Flow: `pending → confirmed → preparing → ready → on_the_way → delivered`. Cancelling (`cancelled`) is possible until `ready`.

| Who | May |
|---|---|
| Customer (own order) | cancel while the order is `pending` |
| Guest with token | the same, for their order only |
| Restaurant owner | all allowed transitions of orders of their restaurants |
| Administrator | all allowed transitions |

Invalid jumps return 409, missing permissions 403.

## Management (`manage/`)

| Endpoint | Access | Purpose |
|---|---|---|
| `manage/restaurants/`, `PUT manage/restaurants/{slug}/hours/` | restaurant, admin | Edit own restaurants. Creating, deleting and assigning owners and cuisines is admin-only |
| `manage/menu-items/` (CRUD) | restaurant, admin | Menu including prices, availability, allergens and option groups |
| `manage/stats/` | restaurant, admin | Statistics, limited to the own restaurants |
| `manage/users/` | admin only | Change roles, block accounts (no deletion) |
| `manage/cuisines/` | admin only | Create, change, delete cuisines (not while restaurants are assigned) |
| `manage/categories/` | admin only | Rename and reorder courses |
