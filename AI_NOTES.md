# AI Notes

Used Claude to help build this. Here's an honest breakdown of what it did vs what I had to sort out myself.

---

## What the AI wrote

Pretty much the first draft of everything:

- **`src/models.py`** — the Pydantic schemas. I asked for `ExpenseCreate` and `Expense` and it gave me something close to what I needed.
- **`src/storage.py`** — the in-memory list and the load/save functions.
- **`src/main.py`** — the FastAPI app and all four endpoints.
- **`tests/test_expenses.py`** — the test cases. It actually wrote more than I asked for (added zero and negative amount tests on its own, which was useful).
- **The setup stuff** — `requirements.txt`, `Dockerfile`, `.dockerignore`, and a rough README.

---

## What broke and what I fixed

Quite a bit needed fixing honestly.

**Pydantic crashed on startup.** The AI wrote `title: str = Field(..., min_length=1)` which looked fine but Pydantic 2.11 throws a `PydanticUserError` when you combine `Field(...)` constraints with a `@field_validator` on the same field that way. Took me a bit to figure out it wanted the `Annotated[str, Field(...)]` pattern instead.

**Deprecation warnings everywhere.** It used `@app.on_event("startup")` for loading the JSON file and `json_encoders` in the model config for date serialization. Both are deprecated in the current FastAPI/Pydantic versions and threw warnings when I ran the app. Rewrote startup to use the `lifespan` context manager and swapped `json_encoders` for `@field_serializer`.

**Tests wouldn't even import.** The AI wrote `from src.main import app` in the test file but pytest couldn't resolve it — `ModuleNotFoundError` straight away. The fix was just adding an empty `conftest.py` at the project root, which makes pytest add the root to `sys.path`. Simple fix but annoying to debug if you don't know why it's happening.

**Count mismatch in docs.** The AI generated 12 tests but kept saying "10 required test cases" in the README and the test file docstring. I caught it during a final read-through and updated both files to say 12. Small thing but would look sloppy to a reviewer.

---

## Stuff I decided not to use

**SQLite / SQLAlchemy** — the AI kept suggesting a database. The assignment says no database, so I ignored this every time it came up.

**Async tests with pytest-asyncio** — it offered to set up an async test client. The synchronous `TestClient` from FastAPI works fine for these endpoints and adding async tests felt like unnecessary complexity for no real benefit.

---

## Design decisions I made myself

**UUIDs instead of integers for IDs.** If the JSON file gets deleted and you restart, an integer counter starts from 1 again and you get collisions. UUIDs don't have that problem.

**Route order in main.py.** The AI happened to register `GET /expenses/total` before `GET /expenses/{id}`, which is actually the correct order — if `/{id}` came first, FastAPI would try to parse the string "total" as a UUID and return a 422. I noticed this and left a comment explaining it so it doesn't get accidentally reordered.

**204 on delete.** Went with `204 No Content` instead of `200 OK` for successful deletes. No body to return, so 204 is cleaner.

**Empty list for unknown categories.** `GET /expenses?category=whatever` returns `[]` with a 200, not a 404. The category is a filter, not a resource — zero results is a valid outcome.

**Test isolation.** Added an `autouse` fixture that wipes the in-memory store and deletes `expenses.json` before each test. Without this the tests bleed into each other depending on run order.

**Non-root user in Docker.** Thought to add a non-root user to the Dockerfile for security. First pass broke expense writes — `COPY` leaves files owned by root, so the app couldn't write `expenses.json` as `appuser`. Added `chown -R appuser:appuser /app` before switching users to fix it.

---

Ran `pytest` on a clean checkout — 12/12 passed. Also built the Docker image and tested the endpoints with curl to make sure everything in the README actually works.
