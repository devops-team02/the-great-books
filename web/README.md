# The Great Books Web API

## Database migrations

Run these commands from the `web/` directory after changing a model:

```bash
flask db migrate -m "[message]" # create a migration
flask db upgrade                # apply migrations
```

## Database models

All models use SQLAlchemy. Unless specified otherwise, a field is nullable; primary keys are non-null. Foreign keys reference the indicated table and column.

### `roles`

| Field | Type | Constraints |
|---|---|---|
| `id` | integer | Primary key, non-null |
| `role_name` | varchar(50) | Unique, non-null |

Seeded roles are `noble`, `knight`, and `commonfolk`.

### `users`

| Field | Type | Constraints |
|---|---|---|
| `id` | integer | Primary key |
| `username` | varchar(50) | Unique, non-null; length 5–20 |
| `photo_url` | text | Nullable |
| `is_white_knight` | boolean | Non-null, default `false` |
| `password` | varchar(255) | Non-null; stores a password hash |
| `role_id` | integer | Non-null; FK to `roles.id` |
| `house_id` | integer | Nullable; FK to `houses.id` |
| `nightwatch` | boolean | Nullable |

Indexes: `role_id`, `house_id`, and a PostgreSQL partial index on `id` for users with `nightwatch = true`.

### `houses`

| Field | Type | Constraints |
|---|---|---|
| `id` | integer | Primary key |
| `name` | varchar(20) | Unique, non-null; length 5–20 |
| `motto` | varchar(30) | Non-null; length 5–30 |
| `owner_id` | integer | Non-null; FK to `users.id` |
| `approved` | boolean | Non-null, default `false` |

### `approvals`

| Field | Type | Constraints |
|---|---|---|
| `id` | integer | Primary key |
| `house_id` | integer | Non-null; FK to `houses.id` |
| `user_id` | integer | Non-null; FK to `users.id` |
| `approved_at` | datetime | Non-null, default UTC now |

### `stats`

| Field | Type | Constraints |
|---|---|---|
| `user_id` | integer | Primary key; FK to `users.id` |
| `strength`, `defense`, `endurance` | integer | Default `10`; each constrained to 0–20 |
| `key` | varchar(64) | Nullable gossip key |
| `next_key` | datetime | Nullable gossip-key renewal time |
| `gossip_target_id` | integer | Nullable; FK to `users.id` |
| `victories`, `defeats` | integer | Default `0` |
| `gold` | integer | Non-null, default `500`; must be non-negative |

### `sessions`

| Field | Type | Constraints |
|---|---|---|
| `id` | varchar(128) | Primary key; session token |
| `user_id` | integer | Non-null; FK to `users.id` |
| `expires_at` | datetime | Non-null |
| `created_at` | datetime | Default UTC now |
| `ip_address` | varchar(128) | Nullable; stores a hashed client IP |
| `remember_me` | boolean | Default `false` |

Index: `(ip_address, user_id)`.

### `requests`

| Field | Type | Constraints |
|---|---|---|
| `id` | integer | Primary key |
| `user_id` | integer | Non-null; FK to `users.id` |
| `house_id` | integer | Non-null; FK to `houses.id` |
| `expires_at` | datetime | Non-null |

### `tournaments`

| Field | Type | Constraints |
|---|---|---|
| `id` | integer | Primary key |
| `lord_id` | integer | Non-null; FK to `users.id` |
| `tournament_date` | varchar(30) | Non-null; title/date label |
| `max_participants` | integer | Non-null; greater than 0 |
| `created_at` | datetime | Non-null, default UTC now |
| `start_date`, `end_date` | datetime | Non-null |

### `participants`

| Field | Type | Constraints |
|---|---|---|
| `id` | integer | Primary key |
| `knight_id` | integer | Non-null; FK to `users.id` |
| `joined_at` | datetime | Non-null, default UTC now |
| `discipline` | varchar(30) | Nullable |
| `weapon` | varchar(50) | Nullable |
| `armor` | varchar(50) | Nullable |
| `tournament_id` | integer | Non-null; FK to `tournaments.id` |

Unique constraint: `(tournament_id, knight_id)`.

### `duels`

| Field | Type | Constraints |
|---|---|---|
| `id` | integer | Primary key |
| `challenger_id`, `opponent_id`, `winner_id` | integer | Non-null; each FK to `users.id` |
| `discipline` | varchar(30) | Non-null |
| `weapon`, `armor` | varchar(50) | Nullable |
| `tournament_id` | integer | Nullable; FK to `tournaments.id` |

### `shop_items`

| Field | Type | Constraints |
|---|---|---|
| `id` | integer | Primary key |
| `item_key` | varchar(50) | Unique, non-null |
| `name` | varchar(80) | Non-null |
| `category` | varchar(20) | Non-null |
| `description` | varchar(255) | Non-null |
| `base_price`, `upgrade_cost` | integer | Non-null; each greater than 0 |
| `stat_field` | varchar(20) | Non-null |
| `stat_bonus` | integer | Non-null, default `1`; greater than 0 |

### `knight_equipment`

| Field | Type | Constraints |
|---|---|---|
| `id` | integer | Primary key |
| `user_id` | integer | Non-null; FK to `users.id` |
| `item_key` | integer | Non-null; FK to `shop_items.id` |
| `category` | varchar(20) | Non-null |
| `tier` | integer | Default `1`; constrained to 1–3 |
| `is_equipped` | boolean | Non-null, default `false` |

Unique constraint: `(user_id, item_key)`.

### `notifications`

| Field | Type | Constraints |
|---|---|---|
| `id` | integer | Primary key |
| `receiver_id` | integer | Non-null; FK to `users.id` |
| `type` | varchar(20) | Non-null |
| `entity_id` | integer | Nullable |
| `payload` | JSON | Non-null |

## Web pages

The server-rendered interface includes `/login`, `/` and `/houses`, `/house`, `/knights`, `/lords`, `/profile`, `/shop`, `/nightwatch`, `/knight-setup`, `/tournaments`, and `/tournaments/<tournament_id>`. Most pages require a session; `/login`, `/knight-setup`, and static assets are exempt from the web authentication guard.

## Authentication

- Authentication uses the `token` cookie (`HttpOnly`, `SameSite=Lax`, path `/`).
- New sessions expire after 24 hours. Login with `remember_me: true` creates a 28-day session.
- Unless noted as public below, API routes require a valid session cookie. Missing, invalid, or expired sessions return `401`; role and ownership restrictions generally return `403`.
- Registration accepts JSON or `multipart/form-data`; profile updates and knight setup accept form data for photo uploads.
- Public API routes: `GET /api/health`, `GET /api/roles`, `GET /api/houses`, and `GET /api/houses/<house_id>/approvals`.

## API endpoints

All routes below are relative to the `/api` prefix unless the full path is shown.

### Health and reference data

- `GET /api/health` — health check; returns service status.
- `GET /api/roles` — list role IDs and names.
- `GET /api/houses` — list houses with `id`, `name`, `motto`, `owner_id`, and `approved`.
- `GET /api/houses/<house_id>/approvals` — list approval records for a house. Public.

### Authentication and profile

- `POST /api/auth/register` — create an account and session. JSON or form fields: `username`, `password`, `role_id`; optional uploaded `photo`. Username length 5–20, password length 8–20. Returns `201` and sets the session cookie.
- `POST /api/auth/login` — authenticate with JSON `username`, `password`, and optional boolean `remember_me`; sets the cookie. Returns `401` for invalid credentials.
- `POST /api/auth/logout` — expire the current session and clear the cookie.
- `GET /api/me` — get the current user, role/house, stats, requests, approvals, duel history, and equipped inventory.
- `PUT` or `PATCH /api/me` — update profile. JSON or form fields may include `username`, noble-only `house_id`, `remove_photo`, `current_password`, and `new_password`; multipart form data may include `photo`. Password changes require the current password.
- `POST /api/me/gossip-key` — knight-only; create/refresh a gossip key. Keys can be renewed once per 24 hours; returns `429` before then.

### Houses and membership

- `POST /api/houses` — noble without a house creates one. JSON: `name` (5–20 characters), `motto` (5–30 characters). Returns `201`; a new house may require noble approvals.
- `GET /api/houses/<house_id>` — get house details.
- `PUT` or `PATCH /api/houses/<house_id>` — update `name` and/or `motto`; only a noble belonging to that house may edit it.
- `DELETE /api/house/` — delete the current user's house; only its owner may do so.
- `GET /api/house` — get the current user's house.
- `POST /api/house/leave` — leave the current house; the owner cannot leave it.
- `GET /api/houses/<house_id>/members` — list members and their stats; only members of that house may access it.
- `POST /api/houses/<house_id>/kick/<target_id>` — cast out a member; noble of that house only.
- `POST /api/houses/<house_id>/request` — request to join an approved house. Commonfolk and users already in a house cannot request; a user can have one active request.
- `GET /api/houses/<house_id>/requests` — list pending join requests; nobles of the house only.
- `POST /api/requests/<req_id>/accept` — accept a join request; nobles of the requested house only.
- `POST /api/requests/<req_id>/reject` — reject a join request; nobles of the requested house only.
- `POST /api/requests/<req_id>/imposter` — mark the requester as an imposter and send them to the Night's Watch; nobles of the requested house only.
- `POST /api/houses/<house_id>/approval` — submit an ownership approval; a noble belonging to a house may approve another house.

### Knights, lords, and Night's Watch

- `GET /api/knights` — list non-banished knights. Combat stats are returned for white knights, the current user, same-house knights, and the knight revealed by the current user's gossip.
- `POST /api/knights/setup` — save a knight's profile. Form fields: optional `is_white_knight` (`"true"` to enable), `strength`, `defense`, `endurance` (each 0–20), and optional `photo`.
- `POST /api/gossip` — reveal another knight's stats. JSON: `key`, `target_id`. Knight-only; one target per key, and a knight cannot reveal a member of their own house.
- `GET /api/lords` — list non-banished nobles.
- `POST /api/nightwatch/<target_id>` — noble-only banishment. Nobles and knights can only be banished by a noble of their own house; commonfolk can be banished by a noble.

### Tournaments and duels

- `GET /api/tournaments` — list tournaments and their dates, capacity, participant count, status, and creator.
- `POST /api/tournaments` — create a tournament; noble-only. JSON fields: `tournament_date` (up to 30 characters), positive `max_participants`, ISO `start_date`, and ISO `end_date` (start before end, end in the future).
- `GET /api/tournaments/<tournament_id>` — get tournament details, participants, and duels.
- `POST /api/tournaments/<tournament_id>/join` — join before registration closes; knight-only. JSON: `discipline` (`joust`, `melee`, or `archery`), `weapon`, `armor`. Registration is limited by `max_participants`.
- `POST /api/tournaments/<tournament_id>/run` — run the tournament; creator-only, with at least two participants, and can only be run once.
- `GET /api/duels` — list the latest 10 duels.
- `POST /api/duels` — immediately run a duel; knight-only. JSON: `opponent_id`, `discipline` (`joust`, `melee`, or `archery`), `weapon`, and `armor`.

### Armory and notifications

- `GET /api/shop` — get the armory catalog, ownership/equipment state, and current gold. Non-knights can view the catalog.
- `POST /api/shop/buy` — knight-only. JSON: `item_key`; purchase and equip an item.
- `POST /api/shop/upgrade` — knight-only. JSON: `item_key`; upgrade owned equipment up to tier 3.
- `POST /api/shop/equip` — knight-only. JSON: `item_key`; equip owned equipment.
- `GET /api/notifications` — list the current user's notifications.
- `DELETE /api/notifications` — clear the current user's notifications.
