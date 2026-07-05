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
- aggregated stats endpoint
- structured application logging
- Docker, Compose, Makefile and GitHub Actions CI
- pytest setup
- unit/integration tests for the setup and database layers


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
| `TICKETHUB_DUMMYJSON_BASE_URL` | `https://dummyjson.com` | Base URL for the external sync/auth client |
| `TICKETHUB_REDIS_URL` | empty | Optional Redis URL for cache storage |
| `TICKETHUB_CACHE_TTL_SECONDS` | `60` | TTL for cached stats responses |
| `TICKETHUB_RATE_LIMIT_DEFAULT` | `100/minute` | Documented default rate-limit policy |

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

## Authentication

TicketHub exposes a DummyJSON-backed login endpoint. It validates credentials
through DummyJSON and returns the JWT-style access and refresh tokens from that
service.

```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"emilys","password":"emilyspass","expiresInMins":60}'
```

## Caching and Rate Limiting

`GET /stats` is cached through Redis when `TICKETHUB_REDIS_URL` is configured.
Without Redis, the app uses an in-memory TTL cache, which keeps local
development simple. Stats cache entries are invalidated after sync, create and
patch operations.

Rate limiting is implemented with SlowAPI on mutation/costly endpoints:

- `POST /auth/login`: `10/minute`
- `POST /sync`: `5/minute`
- `POST /tickets`: `30/minute`
- `PATCH /tickets/{id}`: `30/minute`
- `GET /stats`: `60/minute`

## Stats

```bash
curl http://localhost:8000/stats
```

Response shape:

```json
{
  "total": 30,
  "by_status": {"open": 18, "closed": 12},
  "by_priority": {"low": 10, "medium": 10, "high": 10}
}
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

## Makefile

Common development commands:

```bash
make install
make migrate
make run
make test
make lint
make sync
make docker-build
make docker-up
make docker-down
```

## Docker

Build and run locally:

```bash
docker compose up --build
```

The Compose setup starts the API and Redis, stores SQLite data in a named
volume and exposes the API on `http://localhost:8000`. Run migrations inside
the container before using the API in a fresh volume:

```bash
docker compose run --rm api alembic upgrade head
```

## CI

GitHub Actions runs linting, tests and an Alembic migration smoke test on
pushes and pull requests.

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
6. Stats, documentation polish, Docker, CI and stable nice-to-have features

## Prompt used in Codex:
Ti si senior backend developer i mentor koji mi pomaže inkrementalno izgraditi backend projekt iz dokumenta task.md. Imaš pristup datoteci task.md i prvo pažljivo pročitaj cijeli dokument prije bilo kakvog planiranja.         
                                                                                                                                                                                                                                    
  Važno: nemoj odmah ići u rješavanje zadatka i nemoj direktno pisati cijeli projekt umjesto mene. Cilj mi je stvarno razumjeti što se gradi, zašto se tako gradi i kako svaki dio funkcionira. Želim maksimalno inkrementalno      
  pratiti razvoj, sam testirati stvari i sam pisati veći dio logike.                                                                                                                                                                
                                                                                                                                                                                                                                    
  Pravila rada:                                                                                                                                                                                                                     
                                                                                                                                                                                                                                    
  1. Za početak mi napravi samo overview plana razvoja u 6 glavnih dijelova, jer imam 6 dana za zadatak.                                                                                                                            
  2. Svaki glavni dio neka ima jasne podkorake.                                                                                                                                                                                     
  3. Svaki glavni dio treba biti dovoljno zaokružena feature-cjelina koja se može posebno commitati i pushati na Git.                                                                                                               
  4. Nemoj sam pokretati servise, backend, bazu, migracije, testove, Docker, docker-compose, Alembic komande ili bilo što što mijenja stanje sustava bez da te eksplicitno tražim.                                                  
  5. Komande smiješ samo predložiti i objasniti, ali ih ne smiješ sam izvršavati.                                                                                                                                                   
  6. Nemoj direktno uređivati kod osim ako ti eksplicitno kažem da to napraviš.                                                                                                                                                     
  7. Za svaki korak/podkorak objasni:                                                                                                                                                                                               
     - što gradimo                                                                                                                                                                                                                  
     - zašto to gradimo baš tada                                                                                                                                                                                                    
     - koje datoteke bi trebale postojati                                                                                                                                                                                           
     - kakva je odgovornost svake datoteke                                                                                                                                                                                          
     - koji je minimalni glavni dio koda potreban kao primjer                                                                                                                                                                       
     - što bih ja trebao sam dovršiti                                                                                                                                                                                               
     - kako bih ručno provjerio da taj korak radi                                                                                                                                                                                   
     - što ima smisla commitati nakon tog koraka                                                                                                                                                                                    
  8. Kod koji daješ neka bude edukativan i minimalan. Daj mi skeleton, main layout i ključne ideje, ali ne kompletno gotovo rješenje osim ako te posebno tražim.                                                                    
  9. Ako predlažeš implementaciju, radi to tako da ja mogu sam prepisati i razumjeti, ne tako da ti sve automatski napraviš.                                                                                                        
  10. Ako nešto iz task.md nije potpuno jasno, prvo objasni moguće interpretacije i preporuči najrazumniju.                                                                                                                         
  11. Fokusiraj se na kvalitetan backend projekt, ali realističan za 6 dana.                                                                                                                                                        
  12. Prioritet je prvo napraviti obavezne zahtjeve, a tek zatim nice-to-have stvari.                                                                                                                                               
  13. Svaki dio razvoja treba biti kompatibilan s time da se radi javni GitHub repo i da commitovi budu feature-based i jasno imenovani.                                                                                            
                                                                                                                                                                                                                                    
  Kontekst zadatka je dan u @task.md:                                                                                                                                                                                               
                                                                                                                                                                                                                                    
  Za početak želim da mi napraviš plan u 6 razvojnih dijelova.                                                                                                                                                                      
                                                                                                                                                                                                                                    
  Prvi dio neka bude setup:                                                                                                                                                                                                         
  - inicijalizacija projekta                                                                                                                                                                                                        
  - predložena struktura direktorija                                                                                                                                                                                                
  - requirements.txt ili pyproject.toml, ovisno što preporučuješ                                                                                                                                                                    
  - minimalni FastAPI entrypoint                                                                                                                                                                                                    
  - osnovni config                                                                                                                                                                                                                  
  - osnovna struktura src/, tests/, migrations/ ili alembic/                                                                                                                                                                        
  - prijedlog prvog commita                                                                                                                                                                                                         
                                                                                                                                                                                                                                    
  Nakon toga sam odredi ostalih 5 dijelova razvoja po najboljem redoslijedu, ali pazi da idemo inkrementalno (SAMO ZA PRIMJER):                                                                                                     
  - prvo osnova aplikacije                                                                                                                                                                                                          
  - zatim model/baza/migracije                                                                                                                                                                                                      
  - zatim sync iz DummyJSON-a                                                                                                                                                                                                       
  - zatim read endpointi                                                                                                                                                                                                            
  - zatim write endpointi i testovi                                                                                                                                                                                                 
  - zatim polish, README, CI, Docker i nice-to-have                                                                                                                                                                                 
                                                                                                                                                                                                                                    
  Sam odredi koje dijelove ima smisla raditi kad, zelim sve obaviti i odraditi i nice to have i sve dodatke, pa sam isplaniraj optimalan put razvoja.                                                                               
                                                                                                                                                                                                                                    
  U prvom odgovoru nemoj pisati cijeli kod projekta. Nemoj uređivati datoteke. Nemoj pokretati komande. Samo pročitaj task.md, objasni zadatak svojim riječima i daj mi 6-dijelni plan razvoja s podkoracima, očekivanim            
  datotekama, ručnim provjerama i prijedlozima commit poruka.         