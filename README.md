# Smart Expense Tracker API

A REST API for managing personal expenses, built as a take-home assignment for a Software Engineering Apprenticeship (2026). The API supports creating, listing, filtering, totalling, and deleting expenses. Data is held in memory and persisted to a local `expenses.json` file on every write — no database required.

---

## Tech stack

- **Python 3.12**
- **FastAPI** — API layer with automatic request validation
- **Pydantic v2** — schema and input validation
- **pytest + httpx** — test suite using FastAPI's `TestClient`
- **In-memory store** serialised to `expenses.json` on every mutation

---

## Project structure

```
smart-expense-tracker-api/
  README.md
  AI_NOTES.md
  Dockerfile
  .dockerignore
  conftest.py     # pytest configuration
  requirements.txt
  src/
    main.py       # FastAPI app + route definitions
    models.py     # Pydantic schemas
    storage.py    # in-memory store + JSON file persistence
  tests/
    test_expenses.py
```

---

## Local setup

### 1. Create and activate a virtual environment

**macOS / Linux**
```bash
python -m venv venv && source venv/bin/activate
```

**Windows (PowerShell)**
```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

---

## Running the API

```bash
uvicorn src.main:app --reload
```

The API will be available at `http://127.0.0.1:8000`.

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/expenses` | Create a new expense (returns 201 + created object) |
| `GET` | `/expenses` | List all expenses; optionally filter with `?category=` |
| `GET` | `/expenses/total` | Sum of all expenses; optionally scope with `?category=` |
| `DELETE` | `/expenses/{id}` | Delete by UUID; 404 if not found, 204 on success |

### Example — create an expense

```bash
curl -X POST http://127.0.0.1:8000/expenses \
  -H "Content-Type: application/json" \
  -d '{"title": "Lunch", "amount": 12.50, "category": "Food", "date": "2026-08-01"}'
```

### Example — filter by category

```bash
curl "http://127.0.0.1:8000/expenses?category=Food"
```

### Example — total for a category

```bash
curl "http://127.0.0.1:8000/expenses/total?category=Food"
```

---

## Running the tests

```bash
pytest           # expects: 12 passed
```

All 12 test cases (10 required + 2 additional edge cases) are in `tests/test_expenses.py`.

---

## Docker

### Build the image

```bash
docker build -t expense-tracker .
```

### Run the container

```bash
docker run -p 8000:8000 expense-tracker
```

The API will be reachable at `http://localhost:8000`.

> **Note on data persistence with Docker**: `expenses.json` is written to the container's filesystem. Data will not survive a container restart. To persist data across restarts, mount a host directory:
> ```bash
> docker run -p 8000:8000 -v "$(pwd)/data:/app/data" expense-tracker
> ```
> (and update `_DATA_FILE` in `src/storage.py` to `"data/expenses.json"` accordingly.)

---

## Bonus feature

**Docker support** — see the `Dockerfile` and `.dockerignore` at the repository root.
