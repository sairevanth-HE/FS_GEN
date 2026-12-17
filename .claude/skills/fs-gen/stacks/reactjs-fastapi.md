# Stack: ReactJS + FastAPI (Python 3.14, in memory)

- Slug: `reactjs-fastapi` (was `reactjs-fastapi-sqlite3`, the v1 SQLite/webpack pairing; retired 2026-12-16)
- Format: v2. Read `_shared/v2-project.md` and `_shared/react-vite-frontend.md` first; this file is
  the backend half.
- Reference: setter question 41677 "[ReactJS + FastAPI] Team Expenses" (Hard).
- Runtime: Python 3.14 (`python@3.14`). Verified 2026-12-16 with `uv venv -p 3.14`: clean
  `pip install -r requirements.txt`, sample and hidden suites run, every hidden test fails on the
  skeleton.
- Statement: "Language: Python 3.14", "Framework: FastAPI, Pydantic",
  "Data Storage: In-memory storage using `backend/store.py`". README stack line:
  "Python 3.14 · FastAPI · Pydantic".

## Backend file structure (flat, no package)

```
backend/
  requirements.txt   # verbatim
  pytest.ini         # verbatim
  app.py             # create_app(store=None) + module-level app + uvicorn on 0.0.0.0:8000; complete
  store.py           # in-memory store class with classmethod with_samples(); complete
  <logic>.py         # one module per backend ticket (summary.py, settle.py): the stubs
  tests/test_<feature>.py         # hidden
  sample_tests/test_sample.py     # sample
```

No `__init__.py` in `tests/` or `sample_tests/` (pytest rootdir + `pythonpath = .` resolve
`from app import create_app`). Do not ship `__pycache__`, `.pytest_cache` or `.ruff_cache` (the
reference zip leaked them).

## Verbatim files

```text
fastapi==0.165.2
uvicorn==0.56.0
httpx2==2.18.1
pytest==9.2.0
```

```ini
[pytest]
# Tests import the backend modules from this folder.
pythonpath = .
```

## Infrastructure (pattern)

`app.py`: Pydantic models with `Field` constraints (FastAPI answers 422 on its own), a
`create_app(store: X | None = None)` factory registering every route, 404 via
`HTTPException(status_code=404, detail="<thing> not found")`, a module-level `app = create_app()` and
`uvicorn.run(app, host="0.0.0.0", port=8000)` under `__main__`:

```python
"""Team Expenses API (FastAPI). `python app.py` serves it on http://0.0.0.0:8000."""

from datetime import date
from typing import Literal

import uvicorn
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from settle import settle
from store import ExpenseStore
from summary import summarize

Category = Literal["travel", "food", "software", "office", "other"]

PAGE_SIZE = 20


class ExpenseIn(BaseModel):
    description: str = Field(min_length=1, max_length=120)
    amount: float = Field(gt=0, le=1_000_000)
    category: Category
    paid_by: str = Field(min_length=1, max_length=60)
    spent_on: date
    participants: list[str] = Field(min_length=1, max_length=40)


class Expense(ExpenseIn):
    id: int


class Page(BaseModel):
    items: list[Expense]
    total: int


class Transfer(BaseModel):
    from_person: str
    to_person: str
    amount: float


def create_app(store: ExpenseStore | None = None) -> FastAPI:
    store = store if store is not None else ExpenseStore.with_samples()
    app = FastAPI(title="Team Expenses")

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/expenses", response_model=Page)
    def list_expenses(
        category: Category | None = None,
        start: date | None = None,
        end: date | None = None,
        page: int = Query(default=1, ge=1),
    ) -> dict:
        items, total = store.list(
            category, start, end, limit=PAGE_SIZE, offset=(page - 1) * PAGE_SIZE
        )
        return {"items": items, "total": total}

    @app.post("/api/expenses", response_model=Expense, status_code=201)
    def add_expense(expense: ExpenseIn) -> dict:
        return store.add(expense.model_dump())

    @app.delete("/api/expenses/{expense_id}", status_code=204)
    def delete_expense(expense_id: int) -> None:
        if not store.delete(expense_id):
            raise HTTPException(status_code=404, detail="expense not found")

    @app.get("/api/expenses/summary")
    def expense_summary() -> dict:
        items, _ = store.list()
        return summarize(items)

    @app.get("/api/expenses/settlements", response_model=list[Transfer])
    def expense_settlements() -> list[dict]:
        items, _ = store.list()
        return settle(items)

    return app


app = create_app()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

## Stub convention

Each backend ticket is a module-level function in its own file, called by an existing route. The
docstring starts `TODO(<ID>): <one line>.`, names the argument shapes, says "The response format
and the rules are in the question description.", and the body is
`raise NotImplementedError("<fn> is not implemented yet")` (a 500 when served; under `TestClient` the exception is raised straight into the test, so every
hidden test fails on the skeleton):

```python
"""The team's spending summary, served at GET /api/expenses/summary."""


def summarize(expenses: list[dict]) -> dict:
    """
    TODO(EXP-201): summarise `expenses`.

    Each expense is a dict with description, amount, category, paid_by, spent_on (a
    `datetime.date`) and participants. Rules in the question description.
    """
    raise NotImplementedError("summarize is not implemented yet")
```

Every error is `HTTPException(status_code, detail="...")`, so the body is always `{"detail": ...}`
(404, 409, and FastAPI's own 422); do not add a custom `{"error"}` handler.

Planted bugs go in existing code (a validator in `app.py`, the paging offset in `store.py`), with no
marker.

## Tests (pytest + FastAPI `TestClient`, in process)

`client = TestClient(create_app())` per test (fresh store), assert `status_code` and `.json()`.
Hidden test names `test_<id>_<behaviour>` (`test_exp201_...`). Reference sample file:

```python
from fastapi.testclient import TestClient

from app import create_app


def test_lists_the_sample_expenses_newest_first():
    client = TestClient(create_app())
    response = client.get("/api/expenses")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert [e["description"] for e in body["items"]] == [
        "Design tool licence",
        "Team lunch",
        "Flight to Bengaluru",
    ]


def test_summary_totals_the_sample_expenses():
    client = TestClient(create_app())
    summary = client.get("/api/expenses/summary").json()
    assert summary["total"] == 13649.5
    assert summary["count"] == 3


def test_settlements_are_a_list_of_transfers():
    client = TestClient(create_app())
    transfers = client.get("/api/expenses/settlements").json()
    assert isinstance(transfers, list)
    assert all({"from_person", "to_person", "amount"} <= set(t) for t in transfers)
```

## Platform config (backend)

`framework: FastAPI`, `environment: python@3.14`, `base: python`, `source: backend`, port 8000.

| | Command |
|---|---|
| build | `pip install -r requirements.txt` |
| deploy | `python app.py` |
| tests | `pytest tests --junitxml=xunittest-report.xml` |
| sample_tests | `pytest sample_tests --junitxml=xunittest-report.xml` |
| xmlpath | `xunittest-report.xml` |

These are the setter's FastAPI defaults and match the README. Do not copy the reference's saved
config: its sample command `pytest sample_test.py` points at a file that does not exist
(`sample_tests/test_sample.py` does), so the sample run collects nothing.
