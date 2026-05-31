# Task Manager API

A RESTful CRUD API for task management, built with **FastAPI**, **SQLAlchemy**, and **SQLite**.

---

## Quick Start

```bash
# 1. Install dependencies (uses `.venv` automatically)
uv sync

# 2. Run the server
uv run uvicorn app.main:app --reload

# 3. Open the docs in your browser
#    → http://localhost:8000/docs   (Swagger UI)
#    → http://localhost:8000/redoc  (ReDoc)
```

---

## API Endpoints

| Method | Path                    | Description              | Status Codes        |
|--------|-------------------------|--------------------------|---------------------|
| GET    | `/api/v1/tasks/`        | List tasks (paginated)   | 200                 |
| GET    | `/api/v1/tasks/{id}`    | Get a single task        | 200, 404            |
| POST   | `/api/v1/tasks/`        | Create a task            | 201, 422            |
| PATCH  | `/api/v1/tasks/{id}`    | Partially update a task  | 200, 404, 422       |
| DELETE | `/api/v1/tasks/{id}`    | Delete a task            | 204, 404            |

### Example usage

```bash
# Create a task
curl -s -X POST http://localhost:8000/api/v1/tasks/ \
  -H "Content-Type: application/json" \
  -d '{"title": "Buy groceries", "description": "Milk, eggs, bread"}'

# List all tasks
curl -s http://localhost:8000/api/v1/tasks/

# Update a task (partial — send only what changed)
curl -s -X PATCH http://localhost:8000/api/v1/tasks/1 \
  -H "Content-Type: application/json" \
  -d '{"status": "completed"}'

# Delete a task
curl -s -X DELETE http://localhost:8000/api/v1/tasks/1
```

---

## Project Structure

```
crud/
├── pyproject.toml          # Project metadata & dependencies
├── .gitignore
├── README.md
├── app/
│   ├── __init__.py         # Makes app/ a Python package
│   ├── main.py             # FastAPI app factory & server entry point
│   ├── config.py           # Configuration via environment variables
│   ├── database.py         # SQLAlchemy engine, session, dependency
│   ├── models/
│   │   ├── __init__.py
│   │   └── task.py         # Task ORM model (database table definition)
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── task.py         # Pydantic schemas (request/response validation)
│   ├── crud/
│   │   ├── __init__.py
│   │   └── task.py         # Business logic: create, read, update, delete
│   └── routers/
│       ├── __init__.py
│       └── task.py         # API route definitions (endpoints)
```

---

## File-by-file Walkthrough

### `pyproject.toml` — Project & dependency manifest

Created and managed by `uv`. Lists every package the app needs:

- **fastapi** — async web framework with automatic OpenAPI docs
- **uvicorn** — ASGI server that runs the app
- **sqlalchemy** — ORM for talking to the database
- **aiosqlite** — async driver for SQLite (needed because we use async SQLAlchemy)
- **pydantic-settings** — loads config from environment variables & `.env`

You never touch this file directly — run `uv add <package>` instead.

### `app/config.py` — Centralized settings

```python
class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite+aiosqlite:///./tasks.db"
```

- Reads `DATABASE_URL` from environment (or `.env` file) first; falls back to SQLite.
- To switch to Postgres later, just set `DATABASE_URL=postgresql+asyncpg://...` — no code changes needed.
- The `model_config` enables `.env` file support automatically.

### `app/database.py` — Database engine & session

Three things happen here:

1. **Engine** — `create_async_engine()` manages the connection pool.
2. **Session factory** — `async_sessionmaker()` creates a new session per request.
3. **`get_db()`** — a FastAPI dependency (`Depends(get_db)`) that:
   - Opens a session
   - Hands it to the route handler
   - Commits on success, rolls back on error, always closes

The `Base` class is what every model inherits from.

### `app/models/task.py` — Database table definition

```python
class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int]          # Primary key, auto-increment
    title: Mapped[str]       # Required, max 255 chars
    description: Mapped[str] # Optional
    status: Mapped[TaskStatus]  # Enum: pending / in_progress / completed
    created_at: Mapped[datetime]
    updated_at: Mapped[datetime]
```

- `Mapped[...]` is SQLAlchemy 2.0 style — cleaner than the old `Column()` syntax.
- `TaskStatus` is a Python enum — invalid statuses are rejected before they hit the DB.
- Timestamps use `server_default=func.now()` so the DB generates them.

### `app/schemas/task.py` — Request/response validation

Three Pydantic models:

| Schema | When used | Fields |
|--------|-----------|--------|
| `TaskCreate` | POST body | title (required), description, status |
| `TaskUpdate` | PATCH body | title, description, status — **all optional** |
| `TaskResponse` | GET/POST/PATCH response | id, title, description, status, created_at, updated_at |

- Pydantic automatically validates types, lengths, and required fields — returning 422 with a clear message on bad input.
- `model_config = {"from_attributes": True}` on `TaskResponse` tells Pydantic it can read data from SQLAlchemy model objects.

### `app/crud/task.py` — Database operations

This is the **repository layer** — it separates database logic from HTTP logic.

| Function | SQL equivalent | Returns |
|----------|----------------|---------|
| `get_tasks()` | `SELECT ... LIMIT ... OFFSET ...` | List of Task objects |
| `get_task()` | `SELECT ... WHERE id = ?` | Task or None |
| `create_task()` | `INSERT INTO ...` | Task (with generated id) |
| `update_task()` | `UPDATE ... WHERE id = ?` | Task or None |
| `delete_task()` | `DELETE ... WHERE id = ?` | True / False |

Benefits of this pattern:
- You can test CRUD functions without FastAPI (just pass a session).
- If you switch databases or add caching, only this file changes.
- Each function does exactly one thing — easy to reason about.

### `app/routers/task.py` — HTTP endpoints

Defines the 5 routes under `/api/v1/tasks/`. Each route:

1. Accepts a Pydantic schema as the request body (where applicable)
2. Calls the matching CRUD function
3. Returns proper HTTP status codes (201 for create, 204 for delete, 404 on missing task)
4. Has a docstring so Swagger UI shows helpful descriptions

**Why PATCH instead of PUT?**  
PATCH means "update only what I send" — every field is optional. PUT implies you're replacing the entire resource.

### `app/main.py` — App entry point

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()
```

- The `lifespan` context manager replaces the old `startup`/`shutdown` event hooks.
- On startup: creates all tables that don't exist yet.
- On shutdown: closes the database engine cleanly.
- CORS middleware is enabled so frontend apps can call the API during development.

---

## Why these packages?

| Package | Role | Why not an alternative? |
|---------|------|--------------------------|
| **uv** | Package manager | 10-100x faster than pip; automatically creates virtual envs; lockfile ensures reproducible installs |
| **FastAPI** | Web framework | Auto-generates OpenAPI docs; async-native; fastest Python web framework |
| **uvicorn** | ASGI server | Standard for running FastAPI; supports hot-reload with `--reload` |
| **SQLAlchemy** | ORM | The most mature Python ORM; supports sync/async; easy to switch DB backends |
| **aiosqlite** | SQLite driver | Async SQLite driver required by async SQLAlchemy |
| **Pydantic** | Validation | Built into FastAPI; validates at the edge so your handlers never see bad data |
| **pydantic-settings** | Config management | Reads from env / `.env` with zero boilerplate |

---

## Scaling this app

This architecture is designed so you can grow it without rewriting:

1. **Switch to Postgres** → change `DATABASE_URL` in `.env` (and add `asyncpg`).
2. **Add authentication** → create `app/dependencies/auth.py` with a `get_current_user` dependency, then add it to routes.
3. **Add more models** → create a new file in `app/models/`, a matching schema in `app/schemas/`, CRUD in `app/crud/`, and a router in `app/routers/`.
4. **Add migrations** → install Alembic (`uv add alembic`) and generate migration scripts instead of `create_all`.
5. **Add tests** → use `httpx.AsyncClient` with FastAPI's `TestClient`:

```python
# Example test (requires: uv add pytest httpx)
async def test_create_task(test_db):
    response = await client.post("/api/v1/tasks/", json={"title": "Test"})
    assert response.status_code == 201
```
