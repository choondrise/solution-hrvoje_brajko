# TicketHub

TicketHub is a FastAPI backend service that will sync support tickets from
DummyJSON into a local database and expose read/write REST endpoints over the
local data.

This repository is intentionally built incrementally. The project currently contains the
application skeleton, configuration, health endpoint, async database setup,
the Ticket model, the first Alembic migration and tests for the behavior that
exists so far.

## Current Scope

Implemented:

- `src/` based Python package layout
- FastAPI app factory
- central settings object loaded from environment variables
- `/health` endpoint
- OpenAPI docs
- Alembic folder structure and first ticket migration
- async SQLAlchemy engine/session setup
- Ticket ORM model with source metadata and timestamps
- DummyJSON client and manual `POST /sync` endpoint
- sync service with create/update/skip accounting
- ticket read endpoints with pagination, filters, search and detail payloads
- ticket write endpoints for local create and persisted partial updates
- pytest setup
- unit/integration tests for the setup and database layers

Not implemented yet:

- stats endpoint
- Docker and CI

## Requirements

- Python 3.11

## Setup

Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

Install the project with development dependencies:

```bash
pip install -e ".[dev]"
```

Copy the environment example if you want local overrides:

```bash
cp .env.example .env
```

## Configuration

Settings are read from environment variables with the `TICKETHUB_` prefix.

| Variable | Default | Purpose |
| --- | --- | --- |
| `TICKETHUB_APP_NAME` | `TicketHub` | FastAPI title and health metadata |
| `TICKETHUB_ENVIRONMENT` | `local` | Current runtime environment |
| `TICKETHUB_DEBUG` | `false` | Enables debug mode in FastAPI |
| `TICKETHUB_DATABASE_URL` | `sqlite+aiosqlite:///./tickethub.db` | Async database URL for later SQLAlchemy setup |
| `TICKETHUB_DUMMYJSON_BASE_URL` | `https://dummyjson.com` | Base URL for the future external sync client |

## Database

The project uses SQLAlchemy 2.x with async drivers. SQLite is the default for
local development, while the configuration also supports PostgreSQL through
`postgresql+asyncpg://...`.

The first migration creates the `tickets` table with:

- local primary key `id`
- optional unique `source_id` for DummyJSON records
- `title`, `status`, `priority` and optional `assignee`
- full `source_payload` JSON for source details
- `created_at` and `updated_at` timestamps

Run migrations with:

```bash
alembic upgrade head
```

## Ticket Read API

Read endpoints always use the local database:

```bash
curl http://localhost:8000/tickets
curl 'http://localhost:8000/tickets?status=open&priority=high'
curl 'http://localhost:8000/tickets/search?q=login'
curl http://localhost:8000/tickets/1
```

`GET /tickets` and `GET /tickets/search` return paginated responses with
`items`, `limit`, `offset` and `total`. Detail responses include the full
`source_payload` imported during sync.

## Ticket Write API

Write endpoints also use the local database:

```bash
curl -X POST http://localhost:8000/tickets \
  -H "Content-Type: application/json" \
  -d '{"title":"Investigate payment issue","priority":"high"}'

curl -X PATCH http://localhost:8000/tickets/1 \
  -H "Content-Type: application/json" \
  -d '{"status":"closed","assignee":"ana"}'
```

`POST /tickets` creates local tickets without `source_id` or `source_payload`.
`PATCH /tickets/{id}` supports partial updates for `status`, `priority` and
`assignee`; omitted fields are preserved.

## Sync

DummyJSON is treated as an external seed source. Runtime reads and writes will
use the local database; the sync layer imports source records into `tickets`.

Manual sync endpoint:

```bash
curl -X POST http://localhost:8000/sync
```

Response shape:

```json
{
  "created": 30,
  "updated": 0,
  "skipped": 0
}
```

## Run Locally

```bash
uvicorn tickethub.main:app --reload
```

Useful URLs:

- `http://localhost:8000/health`
- `http://localhost:8000/docs`
- `http://localhost:8000/openapi.json`

## Tests

```bash
pytest
```

Run linting:

```bash
ruff check .
```

## Planned Development

1. Project setup and health endpoint
2. Async database setup, SQLAlchemy ticket model and Alembic migration
3. DummyJSON client and manual sync into the local database
4. Ticket read endpoints with pagination, filtering and search
5. Ticket write endpoints with validation and persistence tests
6. Stats, documentation polish, Docker, CI and optional nice-to-have features

