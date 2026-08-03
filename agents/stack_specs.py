"""generator.md rules + HackerEarth reference-code structures as prompt constants.

Folder structures, file names, and dependency pins below are copied from the real
HackerEarth reference questions (Reference code folders/) so generated projects are
platform-compatible. The workflow steps, output location, and the question ledger
are handled by pipeline.py code, not prompts.
"""

# The supported stacks: slug (CLI value / directory prefix) → display name.
STACKS = {
    "flask-sqlite3": "Flask + SQLite3",
    "nodejs-sqlite3": "NodeJS + SQLite3",
    "fastapi-sqlite3": "FastAPI + SQLite3",
    "django-sqlite3": "Django + SQLite3",
    "reactjs-fastapi-sqlite3": "ReactJS + FastAPI + SQLite3",
    "reactjs-django-sqlite3": "ReactJS + Django + SQLite3",
    "reactjs-flask-sqlite3": "ReactJS + Flask + SQLite3",
    "reactts": "React + TypeScript",
    "angular": "Angular",
    "springboot": "Spring Boot",
    "spring": "Spring (classic)",
}

REACT_STACKS = {"reactjs-fastapi-sqlite3", "reactjs-django-sqlite3", "reactjs-flask-sqlite3"}

# Stacks with no backend part at all — a frontend-only exercise where the API contract is
# documented in the problem statement but never actually implemented/shipped; every test mocks
# the HTTP layer, so nothing needs to be running for a suite to pass or fail on candidate logic.
# services/test_runner.py must never call _backend_kind() for these (see the guard there).
FRONTEND_ONLY_STACKS = {"reactts", "angular"}

# Base iteration ceiling by difficulty — Hard has 2+ logic-complexity items and
# 16 hidden tests vs. Easy's 0 items / 8 tests (see UNIVERSAL_RULES), so it
# needs more read/write round-trips even within the same stack.
_ITER_BASE_BY_DIFFICULTY = {"easy": 50, "medium": 65, "hard": 80}

# React pairings add ~20-25 more files (frontend build/config, src/, components,
# mocks, both test suites) on top of the backend, so they get additional
# headroom on top of the difficulty base rather than a flat override.
_REACT_ITER_BONUS = 20


def max_tool_iterations_for(stack: str, difficulty: str) -> int:
    """Iteration ceiling for file-heavy generation stages (skeleton, solution,
    test generator). Scales by difficulty first (more files/tests at Hard),
    then adds a React-stack bonus on top (more files at every difficulty for
    a full-stack pairing vs. backend-only)."""
    base = _ITER_BASE_BY_DIFFICULTY.get(difficulty, _ITER_BASE_BY_DIFFICULTY["medium"])
    return base + (_REACT_ITER_BONUS if stack in REACT_STACKS else 0)

# Offered when no --domain is given (generator.md: "Ask before assuming a domain").
DOMAIN_SUGGESTIONS = [
    "resource booking/scheduling (rooms, courts, equipment slots — overlap detection)",
    "staff/task assignment (skills, availability, load — capacity-constrained assignment)",
    "lending/inventory (tools, gear, stock — multi-step atomic stock operations)",
    "order/checkout (carts, line items — all-or-nothing checkout + derived totals)",
    "leaderboards/reviews (weighted ranking with tie-breaks)",
    "workflow/ticketing (status state machine with guarded transitions)",
]

UNIVERSAL_RULES = """
# Universal rules (apply to all stacks)

A generated question is valid only if: the skeleton and solution have identical file trees; every
piece of supporting infrastructure (database setup, routing wiring, app bootstrap) is fully
implemented in both; only the business-logic bodies are left for the candidate to fill in the
skeleton; and the problem statement describes exactly what the skeleton actually contains — no
drift between what candidates are told and what they're given.

**No Docker. No test-runner scripts.** Agents never build or run anything themselves — a separate
pipeline stage executes the written suites afterward and requires: every suite passes against the
solution, and the hidden suite fails against the skeleton. Write tests knowing they WILL be run.
Never generate a `Dockerfile`, `docker-compose.yml`,
`run-tests.sh`, or any other script whose purpose is to execute tests or build an image. Never
write test-report artifacts (`xunittest.xml`, `xunittest-report.xml`, `junit.xml`, `unit.xml`),
`package-lock.json`, or binary database files (`.db`, `.sqlite`, `db.sqlite3`) — databases are
created at runtime by the fully-implemented setup code.

**Fully-implemented infrastructure, zero TODOs.** The database connection/schema file
(`database.js`, `db.py`, the DB block inside `main.py`, or Django's `settings.py` database
config) is infrastructure, not an exercise. It must be 100% implemented — schema creation, seed
data, connection handling — with no TODO, no stub, no placeholder the candidate is expected to
open, edit, or complete. The same applies to: app bootstrap/wiring code, route
registration/mounting, model/schema field declarations, and migrations. In EVERY stack, DB files
and migration files (e.g. `database.js`, Django's `migrations/*.py`, the DB setup block in
`main.py`) must never contain a TODO or any line the candidate is expected to edit. Only
business-logic handler bodies are stubbed.

**Seed data strategy.** At startup, seed each entity's table with a small fixed set of rows (3–5
per entity) purely so the running app has visible data to browse/demo — this seeding code is part
of the fully-implemented infrastructure and is never stubbed. Hidden and sample tests must be
independent of this seed data: every test creates whatever rows it needs itself (via the API or a
direct DB insert) at the start of the test, and never assumes a seeded row still exists in its
original state. Never write a test that depends on a specific seeded row's id or exact field
values persisting unmodified.

**Stub convention.** Every stubbed handler consists of:
1. A docstring or comment stating the exact contract: HTTP method + URL, request shape, response
   shape, every status code it can return, and the exact wording of any error message.
2. A body that does nothing real: Python — docstring then `pass` (or `return None`); NodeJS — the
   contract comment then `// Your code goes here` as the entire body; Django views — a docstring
   alone as the entire body. Never a bare empty body with no contract detail.

**Test suites.** Every question ships two test files: a small sample suite (visible to the
candidate) and a full suite (hidden). The sample suite is a strict subset of the hidden suite's
assertions, and every sample test is fully SELF-CONTAINED (creates all data it needs — it must
pass when run alone and when re-run against a reused database). The pipeline executes both suites:
they must pass against the solution and the hidden suite must fail against the skeleton, so:
- Every test must require candidate-written logic. Never a frontend test that only asserts static
  markup the skeleton already renders ("shows an input and a button") — assert fetched data,
  request payloads, or post-interaction state instead.
- Suites clean their own slate at the start (delete/reset the rows or DB they depend on, children
  before parents under foreign keys) so re-runs and shared databases never cause spurious 409s.
- Frontend: give interactive elements stable accessible names (aria-label, button text) and select
  by those; when choosing from a <select> whose options load asynchronously, `await waitFor` for
  the option's text BEFORE firing the change event.

**Hidden-suite size by difficulty**: Easy → exactly 8 hidden test cases. Medium → exactly 12.
Hard → exactly 16. The sample suite is 3–5 of those tests (a strict subset). Because the counts
are tight, every test must earn its slot: no two tests may assert the same behavior, and no filler
trivial happy-path duplicates. At EVERY difficulty, at least 40% of the hidden suite must be
non-happy-path tests (validation failures with concrete violating payloads, boundary values,
negative business-rule tests, edge cases from the design) — a naive implementation with no
validation and no computed fields must fail multiple hidden tests. At Medium/Hard, additionally include at least one test per
non-obvious business rule or cross-entity constraint — a shortcut implementation that ignores the
rule must fail it.

**Difficulty tiers — apply identically across stacks, only the domain and file layout change:**

| | Easy | Medium | Hard |
|---|---|---|---|
| Entities | 1 | 3 or more, with 2+ relationships | 3 or more, with non-trivial invariants |
| Endpoints/operations | 3–4 atomic CRUD | 8 or more, at least 3 enforcing domain logic | full CRUD depth + relational integrity checks, or complex query logic |
| Validation depth | required fields + boundary/type checks (reject empty strings, non-positive quantities/amounts) + correct server-computed fields | required fields + boundary checks + at least one derived/aggregated field | foreign-key-existence checks on writes, server-computed fields, cross-entity rules |
| Algorithmic/logic complexity | none | 1 required, from the list below | 2+ required, from the list below, applied to different entities/endpoints |

Difficulty is not one axis — entity count, relationship count, endpoint count, and validation
depth can move independently. A question can be harder with *fewer* entities if it demands deeper
existence/consistency checks and full CRUD completeness.

**Logic complexity requirement (Medium/Hard).** Medium and Hard questions must implement at least
one (Medium) or two (Hard, on different entities/endpoints — not the same rule restated twice) of:
- **Overlap/conflict detection over ranges** — e.g. a booking is rejected if its time range
  overlaps an existing booking for the same resource; real interval comparison, not equality.
- **Capacity-constrained assignment** — assign to the first eligible candidate matching multiple
  criteria (skill, availability, current load), with an explicit tie-break rule.
- **Multi-step atomic operation across 3+ tables** — e.g. checkout: validate stock for every line
  item, decrement stock, create the order and its line items, and reject the *entire* operation if
  any single item fails (all-or-nothing, never partial).
- **Weighted ranking/scoring** — a derived score from multiple weighted fields, results sorted by
  it, with a defined tie-break rule.
- **State machine with guarded transitions** — only specific from→to status transitions are legal;
  illegal transitions are rejected with a specific error, not silently applied.
- **Combined filter + sort + paginate on one endpoint** — not pagination alone.
- **Reversal/compensation semantics** — an undo operation (refund, cancel, return) that restores
  counters/stock/capacity and rejects double-reversal with a specific error.
- **Denormalized counter kept in sync** — a stored count/total on a parent (e.g. enrolled_count,
  open_tickets) that every child write updates atomically and correctly.
- **Prerequisite/sequential unlocking** — an item is only actionable once its prerequisite
  (self-referential FK) is completed; violations rejected with a specific error.
- **Score/threshold-gated advancement** — an entity advances stage/status only when a computed
  score or count crosses a defined threshold, with auto-transition on crossing (e.g. auto-close,
  auto-complete).
- **Value snapshotting** — a price/name copied onto the child row at write time, so later parent
  edits don't rewrite history (tests pin that old rows keep the snapshot).

A Hard question is **invalid** if a plain CRUD implementation with no branching logic could pass
the hidden test suite — every Hard question must have at least one hidden test that a
naive/shortcut implementation demonstrably fails.

**Solution correctness for logic-complexity items.** The solution's implementation of every
required logic-complexity item must be the general, correct algorithm for that rule — e.g. true
interval-overlap comparison that works for any start/end values, not a hardcoded check that only
happens to work against the seeded rows or the specific values used in the hidden tests.

**Domain quality.** Avoid generic, heavily-templated domains (a bare to-do list, a bare blog, a
bare library catalog) unless a genuinely non-obvious rule is added on top. Prefer domains with a
natural cross-entity constraint that maps onto the logic-complexity list.

**Response and error format — one convention per project, consistent everywhere in it.**
- Success responses return the resource/collection directly as JSON — a single object for a
  single-item read, an array for a list — never wrapped in an envelope like `{"data": ...}`.
- Error responses are `{"error": "<message>"}` for Flask, NodeJS, and Django. FastAPI uses its
  native `{"detail": "<message>"}` (from `HTTPException`) — do not rename this key.
- Standard status codes: 200 for a successful read/update, 201 for a successful create, 200 with a
  confirmation body (e.g. `{"message": "deleted"}`) for a successful delete (never 204), 400 for a
  malformed/missing-field request, 404 for a missing resource or a missing referenced parent id,
  409 for a constraint violation (duplicate, overlap, illegal state transition), and — FastAPI
  only — 422 for Pydantic validation failures (automatic, never hand-rolled).
- A list/collection endpoint with zero matching rows returns **200 with an empty array (`[]`)** —
  never 404. Reserve 404 for a single-resource lookup (get/update/delete by id).
- Update endpoints use **PUT** when they replace the full set of writable fields. Only use PATCH
  when partial-update semantics are a deliberate, stated requirement — never mix PUT and PATCH for
  the same resource within one project.

**Ports.** Every backend runs on port **8000**. Every React frontend dev server runs on port
**5000**. Fixed, not configurable:
- Flask: `app.run(debug=True, host="0.0.0.0", port=8000)`
- Django: run command `python manage.py runserver 0.0.0.0:8000`
- FastAPI: `uvicorn.run(app, host="0.0.0.0", port=8000)`
- NodeJS: `app.listen(process.env.port || 8000)`
- React (webpack-dev-server): `devServer: { port: 5000 }` in `webpack.config.js`

**CORS.** Any backend paired with a React frontend must have CORS fully open (Flask-Cors's
`CORS(app)` / FastAPI's `CORSMiddleware(allow_origins=["*"])` / django-cors-headers with
`CORS_ORIGIN_ALLOW_ALL = True` and the middleware first), because the frontend calls
`http://localhost:8000` cross-origin from port 5000.

**React frontend conventions** (all 3 React pairings — copied from the HackerEarth references):
- Functional components with hooks; files are plain **`.js`** (`App.js`, `index.js`,
  `components/<View>.js`) — never `.jsx` file extensions.
- Routing with **react-router-dom v6** (`BrowserRouter as Router`, `Routes` — NOT `Switch`,
  `<Route path=... element={<View/>}/>` — NOT `component=`, `useNavigate` — NOT `useHistory`),
  wrapped as `<Router basename={`/${process.env.REACT_APP_HASH || ''}/`}>` — the `|| ''` fallback
  is required because `REACT_APP_HASH` is undefined under Jest, and without it `basename` becomes
  the literal string `"/undefined/"` and nothing renders in the frontend test suites.
- HTTP with **axios**, called directly inside components. The backend base URL lives ONLY in
  `src/Constants.js`, exactly:
  ```js
  export const BASE_URL = "http://localhost:8000";
  // export const BASE_URL = `https://he-ide.hackerearth.com/${process.env.REACT_APP_HASH}.backend`;
  ```
  Components `import { BASE_URL } from '../Constants';` — never a literal URL in a component,
  and never a `services/api.js` module.
- UI with **Bootstrap 5** CSS classes (import `bootstrap/dist/css/bootstrap.min.css` once in
  `src/index.js`) and **react-icons** for icons — never semantic-ui. Styles: `src/index.css` +
  `src/App.css` (plus optional per-component css like `components/Header.css`) — never a single
  `styles.css`.
- `src/index.html` is the HtmlWebpackPlugin template (mount point `<div id="root">`).
  `src/index.js` mounts the app the **React 18** way: `import ReactDOM from 'react-dom/client';`
  then `ReactDOM.createRoot(document.getElementById('root')).render(<App/>);` — never the old
  `ReactDOM.render`. `src/__mocks__/axios.js` provides the jest axios mock (axios-mock-adapter is
  also installed for tests that prefer a MockAdapter).
- Frontend test files live at the frontend root: `main.test.js` (hidden) + `sample.test.js`
  (visible sample).
- In the skeleton, markup/JSX, navigation, form input handling, and loading-state scaffolding
  must all be fully wired and functional; only the axios call and the logic that depends on its
  result may be a stub. A skeleton that does not render, does not accept input, or has
  non-functional state is invalid.
"""

PROBLEM_STATEMENT_FORMAT = '''
**Problem statement format.** problem_statement.md must mirror the markdown TEMPLATE below
exactly — same headings, same order, same list style. Angle-bracket placeholders are filled in;
everything else (heading text, bold labels, bullet structure, the Testing/Submission boilerplate)
is kept verbatim. The goal is clean, well-spaced markdown: every section separated by a blank
line, every enumeration a bullet list (never bare lines, which merge into one paragraph when
rendered), code-like values (paths, URLs, methods, status codes, field lists) in backticks.

TEMPLATE (start of file):

# [<Stack>] <Scenario Title>

## Problem statement

<2–4 sentences in plain business language: what system to build and what it must support. At
Medium/Hard, also state every business rule / cross-entity constraint here, clearly enough to
implement without revealing the exact algorithm/code.>

## Technical specifications

**Tech stack**

- Backend: <NodeJS | Flask | FastAPI | Django>
- Frontend: ReactJS            <React stacks only — omit the line otherwise>
- Database: SQLite

**Database model parameters**

- `<table_name>`: [<field>: <type>, <field>: <type>, ...]
- `<table_name>`: [...]        <one bullet per table, matching the skeleton's schema exactly>

**Ports**

- Backend: 8000
- Frontend: 5000               <React stacks only — omit the line otherwise>

## Tasks

Complete the following API Endpoints in `<exact path from the skeleton>`:

- **GET** `/api/products?page=1&limit=10` would return all products with pagination.
- **GET** `/api/products/{id}` would return a single product. If the product with ID is not
  found, return status `404` with an error message.
- **POST** `/api/products` would add a new product to the inventory.

<One such block per file the candidate must edit — heading sentence then one bullet per stubbed
handler ("Complete the following components in `<path>`:" for frontend files). Each bullet:
bolded method, backticked URL, what it does, every status code it can return, and the exact
wording of every error message — word-for-word consistent with the stub's docstring/comment.>

## Testing instructions

- To run any additional commands, use the Terminal. For example, navigate to the '/backend'
  directory in the Terminal and use the command: `<test command>`.
- Use the integrated API testing client in the IDE's left sidebar to test API requests.
- Upon clicking the **Run code** or **Submit code** buttons, access the Build log or Execution
  log to review comprehensive details about the test outcomes.

## Submission instructions

- Clicking **Run code** compiles and runs your code against sample tests, but it will not
  generate scores.
- Clicking **Submit code** runs your code against multiple test cases, assessing different
  scenarios holistically, and the score will be assigned accordingly.

(end of template)

The `<test command>` is `npm run test` for NodeJS/React frontend, `python -m pytest
sample_test.py` for Flask/FastAPI, and `python manage.py test` for Django.

No section may reference a file, endpoint, status code, or error message that doesn't literally
exist in the skeleton. Never mention the hidden test file, db setup/infrastructure files, or any
file the candidate must not edit in the Tasks section.
'''

_FLASK_PLAYBOOK = """
## Playbook: Flask + SQLite3 (mirrors the HackerEarth Flask references)

**File structure — one file, at every difficulty:**
```
backend/
  main.py            (Flask app setup + SQLAlchemy model classes + routes, all together)
  requirements.txt
  test.py            (full/hidden test suite)
  sample_test.py     (visible subset)
```
Do not split into `app.py`/`db.py`/`routes.py`. Do NOT write any `.db` file — SQLite is created at
runtime. Difficulty scales the number of models and routes inside this one `main.py`.

**Routing style — plain `@app.route(...)` function handlers at EVERY tier** (matching the
reference: `@app.route('/users/<int:user_id>', methods=['GET'])`, one function per route, using
`jsonify` and `request`). Do NOT use `flask_restful` `Resource` classes or `api.add_resource(...)`,
even though `Flask_RESTful` stays pinned in requirements.txt.

**Database.** Flask-SQLAlchemy, exactly as the reference:
```python
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///<name>.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)
```
Model classes fully defined with an explicit `__init__`, never stubbed; use
`cascade="all, delete-orphan"` on relationships that need cascade delete. Do NOT seed data inside
`main.py`, and do NOT call `db.create_all()` at import — call it ONLY in the `__main__` block:
`db.create_all()` then `app.run(debug=True, host='0.0.0.0', port=8000)`. The project dir is
read-only during tests, but that is never a problem because the test files point the DB at
in-memory (see Tests) — `main.py`'s file DB is only used by the running dev server.

**Tests — `unittest.TestCase`, in-memory DB (matching the reference).** Both `test.py` and
`sample_test.py` are `unittest.TestCase` classes (run under pytest). In `setUp`, override the DB to
in-memory so no file is ever written and every test starts clean:
```python
class Test<Name>API(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app = app.test_client()
        db.create_all()
        # build all rows this suite needs here (self-contained — no reliance on main.py seed)
    def tearDown(self):
        db.session.remove()
        db.drop_all()
```
Import from main: `from main import app, db, <Model>, ...`. Each test drives `self.app` and asserts
on `json.loads(response.data)`. `sample_test.py` is a strict subset of `test.py`.

**requirements.txt — exact pins (every tier, matching the reference; the xunit report is produced
by `pytest --junitxml`, so no `unittest_xml_reporting`/`xmlrunner`/`Requests`):**
```
Flask==1.1.2
Flask_RESTful==0.3.8
Flask_SQLAlchemy==2.4.3
pytest==7.4.3
Jinja2==2.11.2
MarkupSafe==1.1.1
SQLAlchemy==1.3.18
itsdangerous==1.1.0
Werkzeug==1.0.1
```

**Solution design.** Factor out small reusable helpers used by every handler: a required-field
validator, a date/number parser, and an error-response formatter — never duplicate this logic per
method. Catch `sqlalchemy.exc.IntegrityError` around every write and translate a
unique/foreign-key violation into a 409 with a specific message rather than a raw 500.

**Difficulty tiers** (all as plain `@app.route` functions).
- Easy: 1 model, ~4–5 routes (list, create, get-by-id, update, delete), required-field + boundary
  validation (empty strings, non-positive numbers rejected).
- Medium: 3+ models with real relationships (foreign keys, and at least one join/association
  pattern), 6+ routes, at least one computed/aggregated field exposed via a small model helper
  method reused everywhere it's needed.
- Hard: same or fewer models than Medium but deeper validation — foreign-key-existence checks on
  writes (404 if a referenced parent id doesn't exist), full CRUD completeness on every route,
  correctly serialized nested/joined responses (e.g. ISO-8601 dates).

**Stub convention.** Contract docstring, then `pass` (or `return None`):
```python
@app.route('/events', methods=['GET'])
def get_events():
    \"\"\"Return all events ordered by date, as a JSON list, with status code 200.\"\"\"
    pass
```
"""

_DJANGO_PLAYBOOK = """
## Playbook: Django + SQLite3 (mirrors the HackerEarth Django references)

**File structure by tier:**

Easy (project `project/`, app `app/` — per the Student-management reference):
```
backend/
  manage.py
  requirements.txt
  project/            __init__.py, settings.py, urls.py, wsgi.py, asgi.py
  app/                __init__.py, admin.py, apps.py, models.py, serializers.py, views.py, urls.py
                      migrations/__init__.py, migrations/0001_initial.py
                      tests.py           (full/hidden suite — inside the app)
                      sample_tests.py    (visible subset — inside the app)
```

Medium/Hard (project `backend/`, app `<domain>/` — per the E-commerce/Hotel references):
```
backend/
  manage.py
  requirements.txt
  backend/            __init__.py, settings.py, urls.py, wsgi.py, asgi.py
  <domain>/           __init__.py, admin.py, apps.py, models.py, forms.py, views.py, urls.py
                      migrations/__init__.py, migrations/0001_initial.py
                      templates/<domain>/*.html
  tests/              __init__.py, test.py          (full/hidden suite — a real app,
                                                     listed in INSTALLED_APPS)
  sample_tests/       __init__.py, test.py          (visible subset — also in INSTALLED_APPS)
```
Do NOT write a `db.sqlite3` file — it is created at runtime by migrations.

**Routing/view style by tier.**
- Easy: Django REST Framework — a `ModelSerializer` per model and a `ViewSet` registered through
  `rest_framework.routers.SimpleRouter()` in `project/urls.py`.
- Medium/Hard: plain function-based views returning `render(request, '<template>.html', context)`
  or `JsonResponse`, backed by a `ModelForm` in `forms.py` — no DRF views at these tiers.

**requirements.txt — exact pins:**
- Easy: `Django==3.0.6`, `djangorestframework==3.11.0`, `requests==2.23.0`,
  `unittest-xml-reporting==3.0.2`, `django-nose==1.4.7`, `asgiref==3.2.7`, `pytz==2020.1`,
  `sqlparse==0.3.1`.
- Medium/Hard: `Django==3.2.7`, `django-cors-headers==3.8.0`, `django-nose==1.4.7`,
  `djangorestframework==3.12.4`, `pytz==2021.1`, `sqlparse==0.4.2`, `asgiref==3.4.1`.

**Database & seed.** Standard `DATABASES` sqlite3 config in `settings.py`. Migrations are always
committed as real files (`migrations/0001_initial.py`) — model field declarations complete, never
stubbed. Seed the 3–5 demo rows per entity via a data migration (`migrations/0002_seed.py` using
`RunPython`) — fully implemented, never stubbed. The dev server runs on port 8000.

**Test runner (all tiers — django-nose).** `django-nose` is in the pin list for every tier, so
`settings.py` must add `'django_nose'` to `INSTALLED_APPS`, set
`TEST_RUNNER = 'django_nose.NoseTestSuiteRunner'`, and include this block VERBATIM so the xunit
report is written on every run:
```python
NOSE_ARGS = [
    "--cover-erase",
    "--with-xunit",
    "--xunit-file=xunittest-report.xml",
]
```

**CORS (Medium/Hard, and any tier paired with React).** `corsheaders` in INSTALLED_APPS,
`corsheaders.middleware.CorsMiddleware` FIRST in MIDDLEWARE, `CORS_ORIGIN_ALLOW_ALL = True`.

**Solution design.** Catch `django.db.utils.IntegrityError` on any write that violates a unique
or foreign-key constraint and respond 409 with `{"error": ...}` rather than letting Django's
default error page render.

**Difficulty tiers.**
- Easy: 1 model, 0 foreign keys, a `ViewSet` covering list/create/retrieve/update, with
  required-field + boundary validation (empty strings, non-positive numbers rejected).
- Medium: 3+ models with real foreign-key relationships, at least one precise business rule
  spelled out in the problem statement, multi-step flows that write across more than one model in
  a single request (e.g. checkout deducting stock while creating an order).
- Hard: at least one server-computed/overwritten field (e.g. price derived from a category,
  ignoring any client-submitted value) and a form that deliberately excludes that field from what
  the client can write.

**Stub convention.** A view's stubbed body is a docstring describing the exact contract; the
docstring alone is the entire body (valid Python, no `pass` required), and it must not return a
real response:
```python
def apply_job(request, pk):
    \"\"\"
    Check whether the job is already applied.
    If already applied return {'message': 'Job Already Applied'}.
    Otherwise apply and return {'message': 'Job Applied'}.
    \"\"\"
```
"""

_FASTAPI_PLAYBOOK = """
## Playbook: FastAPI + SQLite3 (mirrors the HackerEarth Taxi-booking reference)

**File structure — one file, at every difficulty:**
```
backend/
  main.py            (SQLAlchemy DB setup + ORM model classes + Pydantic schema classes + routes)
  requirements.txt
  test.py            (full/hidden test suite)
  sample_test.py     (visible subset)
```
Keep everything in one `main.py` — plain `@app.get/post/put/delete` decorators, no APIRouter, no
`database.py`/`models.py`/`schemas.py` split. Do NOT write any `.db` file.

**requirements.txt — exact pins:**
```
fastapi==0.104.1
uvicorn==0.24.0
sqlalchemy==1.4.50
pydantic==2.5.0
pytest==7.4.3
httpx==0.25.1
```

**Runtime is Python 3.8 — CRITICAL.** The grader runs 3.8, so 3.9+ syntax crashes at import.
- Type hints: ALWAYS `from typing import List, Optional, Dict` and write `List[XResponse]`,
  `Optional[int]`, `Dict[str, int]`. NEVER the PEP 585 builtins `list[...]`/`dict[...]`/`tuple[...]`
  and NEVER `X | None` / `X | Y` unions — both are 3.9/3.10-only and fail on 3.8.
- A list route's response is `response_model=List[XResponse]`, not `response_model=list[XResponse]`.

**Database.** SQLAlchemy ORM, exactly as the reference:
```python
SQLALCHEMY_DATABASE_URL = "sqlite:///./<name>.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()
```
`Base.metadata.create_all(bind=engine)` runs unconditionally at import time. Do NOT seed data in
`main.py` — test data is created inside the tests. A generator-based `get_db()` dependency
(`db = SessionLocal(); yield db` inside try/finally) is injected via `Depends(get_db)` into every
route. None of this is ever stubbed. `uvicorn.run(app, host="0.0.0.0", port=8000)` in `__main__`.
The project dir is read-only during tests, but that is never a problem because the test files
override `get_db` to a separate test DB and manage its schema themselves (see Tests).

**Tests — pytest + TestClient + dependency override (matching the reference).** Both `test.py` and
`sample_test.py` build a separate test engine, override the dependency, and create/drop the schema
per test:
```python
from fastapi.testclient import TestClient
from main import app, Base, get_db, <Model>
engine = create_engine("sqlite:///./test.db", connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
def override_get_db():
    try:
        db = TestingSessionLocal(); yield db
    finally:
        db.close()
app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)
@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
```
Tests are self-contained (create their own rows via `client.post(...)`). `sample_test.py` is a
strict subset of `test.py`.

**Pydantic schema convention.** For every entity define: a `*Create` schema (request body, no
server-assigned fields), a `*Response` schema (Pydantic v2: `model_config = ConfigDict(from_attributes=True)`
via `from pydantic import ConfigDict` — NOT the deprecated `class Config`), and a
`*Update` schema when partial updates are supported. Rely on FastAPI's automatic 422 response for
malformed/missing fields — state this explicitly in the problem statement.

**Solution design.** Let Pydantic handle field-level validation (the automatic 422) — route bodies
only handle business-level checks: existence (404), conflicts (409), and the required
logic-complexity rule(s). Raise `HTTPException(status_code=..., detail="...")` for every
business-level failure. Wrap writes in try/except around the session commit, catch
`IntegrityError`, call `db.rollback()`, and translate it to 409.

**Difficulty tiers.**
- Easy: 1 entity, 0 relationships, 5 full-CRUD routes (list, create, get-by-id, update, delete),
  with boundary validation beyond Pydantic's automatic 422 (e.g. reject empty strings and
  non-positive quantities/amounts with a specific 400/422 detail).
- Medium: 3+ entities with real relationships (FK columns or ORM `relationship()`), at least one
  derived/aggregated response field.
- Hard: foreign-key-existence validation returning 404 with a specific `detail` message, deeper
  cross-entity business rules layered on top of full CRUD.

**Stub convention.** Docstring describing the exact contract, followed by `pass`:
```python
@app.get("/bookings/{booking_id}", response_model=BookingResponse)
def get_booking(booking_id: int, db: Session = Depends(get_db)):
    \"\"\"
    Retrieve a booking by id.
    Response: booking JSON with status 200, or status 404 if not found.
    \"\"\"
    pass
```
"""

_NODEJS_PLAYBOOK = """
## Playbook: NodeJS + SQLite3 (mirrors the HackerEarth Hotel/Library references)

**File structure — flat backend root, single router, at every difficulty:**
```
backend/
  index.js           (the express app defined inline: express.json() middleware, mounts
                      routes.js at /api, `module.exports = { app }`, listens on
                      `process.env.port || 8000` — fully implemented; no cors, matching the
                      reference)
  database.js        (sqlite3 connection on a db FILE inside the OS temp dir — os.tmpdir(), a
                      writable location — NOT the project dir, which is read-only during tests;
                      CREATE TABLE IF NOT EXISTS for every entity + seed inserts + promise query
                      helpers — 100% implemented, ZERO TODOs; infrastructure the candidate never edits)
  routes.js          (ONE express.Router() holding ALL endpoint stubs — this is the only file the
                      candidate completes)
  package.json
  tests/
    index.test.js    (full/hidden test suite — supertest against the exported app)
    sample.test.js   (visible subset)
```
Do NOT create `src/`, `controllers/`, per-entity route files, `server.js`, or any `.db` file.
All endpoints live in the single `routes.js`, mounted at `/api` (URLs look like `/api/hotels`,
`/api/hotels/:id`).

**package.json — copy this VERBATIM, byte-for-byte, exactly as in the reference (same field
order, same name, no additions — do NOT add cors or rename it):**
```json
{
  "name": "socialmediaapi",
  "version": "1.0.0",
  "description": "",
  "main": "index.js",
  "scripts": {
    "test": "jest --forceExit --runInBand",
    "start": "nodemon index.js",
    "sample_tests": "jest --forceExit --runInBand --verbose --ci --testResultsProcessor=\\"jest-junit\\" -- sample.test.js",
    "main_tests": "jest --forceExit --runInBand --verbose --ci --testResultsProcessor=\\"jest-junit\\" -- index.test.js"
  },
  "keywords": [],
  "author": "",
  "license": "ISC",
  "devDependencies": {
    "jest": "^27.2.0",
    "jest-junit": "^12.2.0",
    "jest-junit-reporter": "^1.1.0",
    "nodemon": "^2.0.12",
    "supertest": "^6.1.6"
  },
  "dependencies": {
    "express": "^4.17.1",
    "sqlite": "^4.0.23",
    "sqlite3": "^5.0.2"
  },
  "jest-junit": {
    "suiteName": "jest tests",
    "outputDirectory": ".",
    "outputName": "xunittest-report.xml",
    "uniqueOutputName": "false",
    "classNameTemplate": "{classname}",
    "titleTemplate": "{title}",
    "ancestorSeparator": " › ",
    "usePathForSuiteName": "true"
  }
}
```

**`database.js` responsibility.** `const sqlite3 = require('sqlite3').verbose();` opening a normal
on-disk sqlite FILE, but in a WRITABLE directory — build the path with
`const path = require('path'); const os = require('os'); const DB_PATH = path.join(os.tmpdir(), '<name>.db');`
then `new sqlite3.Database(DB_PATH)`. NEVER open `./<name>.db` in the project dir: that directory is
mounted READ-ONLY when the tests run, so the first write (the startup seed) fails with
`SQLITE_READONLY: attempt to write a readonly database`, and the failed seed then cascades into
`SQLITE_CONSTRAINT: FOREIGN KEY constraint failed` on later inserts. Delete any stale file first
(`const fs = require('fs'); if (fs.existsSync(DB_PATH)) fs.unlinkSync(DB_PATH);`) so every run starts
from a clean, freshly-seeded database. Then `PRAGMA foreign_keys = ON`, `CREATE TABLE IF NOT EXISTS`
for every entity, seed inserts, and promise helpers (`runQuery`, `getQuery`, `allQuery`) exported
for routes.js. When capturing an autoincrement id from an insert, use a non-arrow
`function(err) { ... }` callback so `this.lastID` resolves correctly.

**Seeding — order matters, or the app crashes on boot.** The DB is deleted and recreated on every
start (above), so it is ALWAYS empty — do NOT guard seeds with a `SELECT COUNT(*)` check, and NEVER
issue seed INSERTs from inside a `db.get(...)`/`db.all(...)` callback. `db.serialize()` only orders
statements issued synchronously inside its callback; an INSERT issued from an async callback runs in
node-sqlite3's parallel mode where order is NOT guaranteed, so a child-table row (e.g. `loan_items`)
can hit the engine before its parent (`loans`) is committed → `SQLITE_CONSTRAINT: FOREIGN KEY
constraint failed`, emitted as an unhandled `'error'` event that crashes the process right after
"Server running on port 8000". Instead, seed UNCONDITIONALLY, in FK-safe parent→child order, using
ONE of these two patterns:
  1. All `db.run(INSERT ...)` calls placed directly (top-level) inside the single `db.serialize(() => {
     ... })` block, right after the CREATE TABLEs — never nested in another statement's callback.
  2. An `async function seed()` that `await runQuery(...)` for each INSERT in parent→child order,
     called once at startup.
Every seed statement must surface its error (a `function(err){ if (err) throw err; }` callback, or
`await` + try/catch) rather than a bare `db.run` with no error handling.

**Routes responsibility.** Every handler in `routes.js` performs the business logic using
`database.js`'s helpers and sends the JSON response. Catch a `SQLITE_CONSTRAINT` error and
respond 409 with a specific message rather than a raw 500. Parse every `:id` route param with
`parseInt(req.params.id, 10)` and respond 400 with a specific message if it isn't a valid
integer, before querying the database. Register collection sub-routes (`/api/things/stats`,
`/api/things/schedule`) BEFORE `/api/things/:id` so Express doesn't shadow them. Implement
partial updates with `COALESCE(?, column)` in the UPDATE statement rather than read-modify-write.

**Difficulty tiers.**
- Easy: 1 table, 3–4 routes, no relationships, required-field + boundary validation (empty
  strings, non-positive numbers rejected with 400 and a specific message).
- Medium: 2+ tables, 5+ routes total, explicit pagination (`page`/`limit` query params with
  sensible defaults) on at least one list endpoint, deliberately asymmetric status-code rules
  across similar-looking endpoints (e.g. 404 for a missing resource on one route, 400 for a
  missing required field on another).
- Hard: 2+ tables with a real foreign key, a join/filter endpoint that combines data across the
  relationship (e.g. `GET /api/genres/:id/books`), manual FK-existence validation inside the
  handler, and stricter REST status codes (201 on successful creation, not 200).

**Stub convention.** Contract comment block, then `// Your code goes here` as the entire body:
```js
// routes.js
// POST /api/hotels — body: { name, city, rooms }
// On success: 201 with the created hotel record.
// On missing "name": 400 { error: "name is required" }
router.post('/hotels', (req, res) => {
  // Your code goes here
});
```
"""

_REACT_FRONTEND = """
**Frontend file structure (identical across all 3 React pairings — copied from the references):**
```
frontend/
  package.json
  webpack.config.js
  .babelrc  .eslintrc  .prettierrc  .env  .gitignore
  main.test.js         (full/hidden frontend test suite)
  sample.test.js       (visible subset)
  src/
    index.html         (HtmlWebpackPlugin template, <div id="root">)
    index.js  index.css
    App.js    App.css
    Constants.js       (BASE_URL — localhost active, HE-IDE line commented)
    components/        (one .js file per page/view; optional per-component .css)
    __mocks__/axios.js (jest axios mock)
```

**frontend/package.json — copy this VERBATIM, byte-for-byte, exactly as in the reference (same
field order, no additions, no omissions):**
```json
{
  "name": "frontend",
  "version": "0.1.0",
  "private": true,
  "dependencies": {
    "@babel/plugin-transform-runtime": "7.18.10",
    "@babel/polyfill": "7.10.1",
    "@testing-library/dom": "7.31.2",
    "@testing-library/jest-dom": "5.16.3",
    "@testing-library/react": "12.1.4",
    "@testing-library/user-event": "13.5.0",
    "axios": "0.21.1",
    "axios-mock-adapter": "2.1.0",
    "react": "18.2.0",
    "react-dom": "18.2.0",
    "react-icons": "4.4.0",
    "react-router-dom": "6.22.3",
    "bootstrap": "5.3.3"
  },
  "scripts": {
    "start": "webpack-dev-server --hot --mode development --host 0.0.0.0",
    "build": "webpack --mode production",
    "test": "jest --testTimeout=10000 --verbose --ci --testResultsProcessor=\\"jest-junit\\"",
    "sample_tests": "jest --testTimeout=10000 --verbose --ci --testResultsProcessor=\\"jest-junit\\" -- sample.test.js",
    "main_tests": "jest --testTimeout=10000 --verbose --ci --testResultsProcessor=\\"jest-junit\\" -- main.test.js"
  },
  "devDependencies": {
    "@babel/core": "7.10.2",
    "@babel/plugin-proposal-class-properties": "7.10.1",
    "@babel/plugin-proposal-object-rest-spread": "7.10.1",
    "@babel/preset-env": "7.10.2",
    "@babel/preset-react": "7.10.1",
    "babel-loader": "8.1.0",
    "css-loader": "3.5.3",
    "ejs-loader": "0.5.0",
    "eslint-config-airbnb": "18.1.0",
    "eslint-config-prettier": "6.10.1",
    "eslint-plugin-jsx-a11y": "6.2.3",
    "eslint-plugin-prettier": "3.1.2",
    "file-loader": "6.0.0",
    "html-webpack-plugin": "4.3.0",
    "jest": "26.6.3",
    "jest-junit": "12.0.0",
    "prettier": "2.0.4",
    "style-loader": "1.2.1",
    "svg-url-loader": "6.0.0",
    "url-loader": "4.1.0",
    "webpack": "4.43.0",
    "webpack-cli": "3.3.11",
    "webpack-dev-server": "3.11.0"
  },
  "jest-junit": {
    "suiteName": "jest tests",
    "outputDirectory": ".",
    "outputName": "xunittest-report.xml",
    "uniqueOutputName": "false",
    "classNameTemplate": "{classname}",
    "titleTemplate": "{title}",
    "ancestorSeparator": " › ",
    "usePathForSuiteName": "true"
  }
}
```

**webpack.config.js — copy this VERBATIM, byte-for-byte:**
```js
const path = require('path');
const webpack = require('webpack');
const HtmlWebpackPlugin = require('html-webpack-plugin');

const APP_DIR = path.resolve(__dirname, 'src');
const BUILD_DIR = path.resolve(__dirname, 'build');
const env = process.env.NODE_ENV || 'development';

module.exports = {
  entry: ['@babel/polyfill', `${APP_DIR}/index.js`],
  output: {
    path: BUILD_DIR,
    filename: `bundle.js`,
    publicPath: `/${process.env.REACT_APP_HASH}/`,
  },
  mode: env,
  devtool: env === 'development' ? 'source-map' : null,
  resolve: {
    extensions: ['.js', '.jsx'],
  },
  module: {
    rules: [
      {
        test: /\\.js$/,
        loader: 'babel-loader',
        exclude: '/node_modules/',
      },
      {
        test: /\\.jsx$/,
        loader: 'babel-loader',
        exclude: '/node_modules/',
      },
      {
        test: /\\.css$/,
        use: ['style-loader', 'css-loader'],
      },
      {
        test: /\\.(png|jpe?g|gif)$/,
        loader: `url-loader?limit=10000&name=img/[name].[ext]`,
      },
      {
        test: /\\.svg$/,
        use: [
          {
            loader: 'svg-url-loader',
            options: {
              limit: 10000,
            },
          },
        ],
      },
    ],
  },
  plugins: [
    new HtmlWebpackPlugin({
      template: `${APP_DIR}/index.html`,
      filename: 'index.html',
      inject: 'body',
    }),
    new webpack.DefinePlugin({
      'process.env.REACT_APP_HASH': JSON.stringify(process.env.REACT_APP_HASH),
    }),
  ],
  devServer: {
    contentBase: BUILD_DIR,
    compress: true,
    port: 5000,
    historyApiFallback: true,
    disableHostCheck: true,
  },
  watchOptions: {
    ignored: /node_modules/,
  },
};
```

**.babelrc** (verbatim):
```json
{
  "presets": ["@babel/preset-env", "@babel/preset-react"],
  "plugins": [
    "@babel/plugin-proposal-class-properties",
    "@babel/plugin-proposal-object-rest-spread",
    "@babel/plugin-transform-runtime"
  ]
}
```
**.env** (verbatim): `PORT=5000`. **.prettierrc**: `{ "tabWidth": 2, "singleQuote": true }`.
**.eslintrc**: airbnb + prettier config as in the references.
**src/__mocks__/axios.js** (verbatim — all 4 methods; a mock missing `put`/`delete` breaks any test
that exercises an update or delete flow):
```js
export default {
  get: jest.fn(() => Promise.resolve({ data: {} })),
  post: jest.fn((data) => Promise.resolve({ data: {} })),
  put: jest.fn((data) => Promise.resolve({ data: {} })),
  delete: jest.fn(() => Promise.resolve({ data: {} })),
};
```
Test files activate this manual mock with plain `jest.mock('axios');` (no factory argument) right
after `import axios from 'axios';`. Never `jest.mock('axios', () => axios)` or any other factory
that references `axios` itself — it reads the out-of-scope import inside the mock factory and jest
fails to even load the suite.

**Frontend stub convention** (only the axios call INSIDE the helper is stubbed — everything that
calls the helper and renders its result is fully-wired infrastructure in BOTH trees):
```js
const getCourses = async () => {
  /*
  Complete the following code to get list of courses from backend url=BASE_URL+'/courses'
  return response.data
  */
};
```
**The wiring around the stub is NEVER stubbed — it is present and identical in skeleton AND solution.**
The ONLY difference between the two trees is the commented-out body of the helper. A component MUST
already: (1) call the fetch helper from `useEffect(() => { load(); }, [])` on mount, (2) `setState`
with what the helper returns, (3) render that state (`items.map(...)`), and (4) wire every form's
`onSubmit` to call the post/put helper with the payload, then re-fetch. Concretely:
```js
function Courses() {
  const [courses, setCourses] = useState([]);      // wired
  const [error, setError] = useState('');          // wired
  const load = async () => {                        // wired — calls the stubbed helper
    try { setCourses(await getCourses()); } catch (e) { setError('Failed to load'); }
  };
  useEffect(() => { load(); }, []);                 // wired — fetch on mount
  const onSubmit = async (e) => {                   // wired — POST then refetch
    e.preventDefault();
    try { await createCourse(payload); load(); } catch (e) { setError('Failed to create'); }
  };
  return (/* wired JSX: form + courses.map(c => <li>{c.name}</li>) + error/empty states */);
}
```
A generated component whose solution never calls `axios.get`/`axios.post`, or fetches but never
`setState`s/renders, is BROKEN — the mandatory tests below must fail such a component.

**Frontend difficulty tiers:** Easy = 3–4 simple pages with no route parameters; Medium = 6–7
components with parameterized routes and at least one derived/aggregate view; Hard = a view that
surfaces one of the backend's required logic-complexity outcomes directly (e.g. a
rejected-overlap error shown inline, or a ranked list from a weighted-scoring endpoint) and/or a
non-CRUD aggregate read combining data from 2+ endpoints. For a medium/hard "list with related
child data" view, nest the related data directly in the response payload (built inside the
backend view) rather than requiring the frontend to make follow-up requests per row.

**Frontend test mock accounting.** In main.test.js/sample.test.js, `beforeEach` must call
`jest.resetAllMocks()` and re-establish default resolved values for get/post/put/delete
(`clearAllMocks` does NOT drop leftover mockResolvedValueOnce queues — they leak across tests).
Each test queues exactly as many `mockResolvedValueOnce` responses as the component's flow
actually performs — count the mount fetch AND every re-fetch after a create/update/delete
(components reload their list even after a FAILED mutation); an exhausted queue silently returns
the default `{ data: {} }` and empties the rendered list.

**CSS imports live ONLY in `src/index.js`.** Never `import './X.css'` inside `App.js` or any
component — jest (which runs main.test.js/sample.test.js against the components) cannot parse CSS
and the whole suite fails to load. Import every stylesheet once in `src/index.js`; webpack still
bundles them for the running app.

**Mandatory wiring assertions (make the axios wiring provable — a non-wired solution MUST fail).**
Static "renders an input and a button" tests are banned (they pass on a dead component). Instead,
for every view the hidden suite MUST include:
- **List/read view:** queue a `mockResolvedValueOnce` with a known item, then assert BOTH
  `expect(axios.get).toHaveBeenCalledWith(expect.stringContaining('/<path>'))` AND that the item's
  field text renders (`await screen.findByText('<known value>')`). This fails a component that
  never calls GET (#4) or never renders the fetched data (#6).
- **Create view:** fill the form, submit, then assert `expect(axios.post).toHaveBeenCalledWith(...,
  <expected payload>)` AND that the new item appears after the refetch. This fails a component
  whose submit never calls POST (#5).

**No orphan endpoints.** Every entity the flow needs must be creatable from the UI — if the
backend has a POST for it, there is a page (wired into the routes and navbar) with a form for it.
Give every interactive element a stable accessible name (aria-label on inputs, distinct button
text) so tests select by them. Components must render an explicit error state when a request
fails and an explicit empty state ("No X found.") when a list is empty — tests pin both.
"""

_REACT_FLASK_BACKEND = """
**Backend (ReactJS + Flask) — structure depends on tier (per the references):**

Easy (Course-application reference) — single file:
```
backend/
  main.py            (Flask + flask_sqlalchemy models + plain @app.route function
                      handlers, all together, per the routing style above;
                      CORS(app) enabled; port 8000)
  requirements.txt   (the Flask Easy/Medium pin list + Flask_Cors==3.0.10)
  test.py            (full/hidden suite)
  sample_test.py     (visible subset)
```

Medium/Hard (Library-management reference) — modular:
```
backend/
  app.py             (entry: creates app, CORS(app), db.init_app(app), registers every blueprint
                      with url_prefix='/api/<domain>', db.create_all() + seed in app context,
                      app.run(host="0.0.0.0", port=8000) — fully implemented)
  db.py              (`db = SQLAlchemy()` instance — fully implemented)
  models/
    <Entity>.py      (one model class per file — fully implemented, never stubbed)
  routes/
    <entity>Routes.py (Flask Blueprint, function-per-route stubs: docstring + pass; ALL stubbing
                       happens here)
  requirements.txt   (same pins as above)
  test.py            (full/hidden suite)
  sample_test.py     (visible subset)
```
Follow the standalone Flask playbook above for response/error handling, IntegrityError→409, and
difficulty scaling of models/routes.
"""

_REACT_DJANGO_BACKEND = """
**Backend (ReactJS + Django) — per the Jobsite/Bookshow references, ALL tiers:**
```
backend/
  manage.py
  requirements.txt   (the Django Medium/Hard pin list: Django==3.2.7, django-cors-headers==3.8.0,
                      django-nose==1.4.7, djangorestframework==3.12.4, pytz, sqlparse, asgiref)
  backend/           __init__.py, settings.py, urls.py, wsgi.py, asgi.py
  <domain>/          __init__.py, admin.py, apps.py, models.py, serializers.py, views.py, urls.py
                     migrations/__init__.py, migrations/0001_initial.py (+ 0002_seed.py)
  tests/             __init__.py, test.py          (full/hidden suite, in INSTALLED_APPS)
  sample_tests/      __init__.py, test.py          (visible subset, in INSTALLED_APPS)
```
- Views are DRF **function-based `@api_view([...])` views** with `ModelSerializer`s — NOT
  ViewSets, NOT template pages — at every tier (this differs from standalone Django).
- django-cors-headers enabled (`CorsMiddleware` first, `CORS_ORIGIN_ALLOW_ALL = True`).
- Stub convention: `@api_view` decorator + docstring-only body (see the standalone Django
  playbook). Difficulty scaling follows the standalone Django tiers.
- Do NOT write `db.sqlite3` — migrations create it at runtime.
"""

_REACT_TS_PLAYBOOK = """
## Playbook: React + TypeScript (frontend-only — no backend is generated for this stack)

**This stack ships frontend code only.** The design's `api_contract` is documented in the problem
statement exactly as if a backend existed, but no `backend/` directory, server code, or database is
ever generated. Every test mocks axios, so nothing needs to actually be running (locally or in
production) for a suite to pass or fail purely on the candidate's logic.

**File structure — one file, at every difficulty:**
```
frontend/
  package.json
  webpack.config.js
  tsconfig.json
  .babelrc  .eslintrc  .prettierrc  .env  .gitignore
  main.test.tsx        (full/hidden frontend test suite)
  sample.test.tsx       (visible subset)
  src/
    index.html          (HtmlWebpackPlugin template, <div id="root">)
    index.tsx  index.css
    App.tsx    App.css
    Constants.ts         (BASE_URL — localhost active, HE-IDE line commented, same convention as
                          the plain-JS React stacks)
    components/          (one .tsx file per page/view; optional per-component .css)
    __mocks__/axios.ts    (jest axios mock, TS-typed)
```

**package.json** — same dependency set as the plain-JS React stacks' verbatim block (react 18.2.0,
react-dom 18.2.0, react-router-dom 6.22.3, axios 0.21.1, bootstrap 5.3.3, react-icons 4.4.0,
testing-library packages), plus:
```json
"typescript": "5.4.5",
"ts-loader": "8.4.0",
"ts-jest": "29.1.2",
"@types/react": "18.2.79",
"@types/react-dom": "18.2.25",
"@types/jest": "29.5.12",
"@types/node": "20.12.7"
```
Add a `"jest"` config block — needed for ts-jest to actually transform `.tsx`; raw jest has no idea
how to parse TypeScript without it, and omitting this silently breaks every suite:
```json
"jest": {
  "preset": "ts-jest",
  "testEnvironment": "jsdom"
}
```
Everything else (`scripts`, the `jest-junit` block) is copied verbatim from the plain-JS React
`package.json`.

**tsconfig.json** (verbatim):
```json
{
  "compilerOptions": {
    "target": "es5",
    "lib": ["dom", "dom.iterable", "esnext"],
    "allowJs": true,
    "skipLibCheck": true,
    "esModuleInterop": true,
    "allowSyntheticDefaultImports": true,
    "strict": true,
    "forceConsistentCasingInFileNames": true,
    "noFallthroughCasesInSwitch": true,
    "module": "esnext",
    "moduleResolution": "node",
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": false,
    "jsx": "react"
  },
  "include": ["src"]
}
```

**webpack.config.js** — identical to the plain-JS React stacks' verbatim config, with these two
changes only:
- `entry: ['@babel/polyfill', './src/index.tsx']` (not `index.js`).
- `resolve.extensions: ['.js', '.jsx', '.ts', '.tsx']`, and add one rule ahead of the `.js`/`.jsx`
  rules: `{ test: /\\.(ts|tsx)$/, loader: 'ts-loader' }`. TypeScript compiles via **ts-loader**,
  never via `@babel/preset-typescript`. Keep the existing `.js`/`.jsx` → `babel-loader` rules
  unchanged (legacy fallback only — nothing under `src/` is ever `.js`/`.jsx` in this stack).

**.babelrc, .eslintrc, .prettierrc** — copied verbatim from the plain-JS React stacks, unchanged
(Babel still handles any stray non-TS file; TS itself never goes through it).

**.env** — a real env file (`REACT_APP_HASH=`) — never JSON content of any kind, and never left
empty (webpack's `DefinePlugin` reads `process.env.REACT_APP_HASH` at build time).

**Component conventions** — identical to the plain-JS React rules below, just authored in `.tsx`
with real typing: every component's props get an `interface <Name>Props`, every `useState<T>()`
call is explicitly typed (never left to bare-literal inference), every event handler parameter is
typed (`React.FormEvent<HTMLFormElement>`, `React.ChangeEvent<HTMLInputElement>`, etc.), and every
fetch/mutate helper has an explicit typed return (`Promise<XResponse>` / `Promise<XResponse[]>`).
This is the one place this playbook deliberately goes further than a bare "add `.tsx`" port: a
TypeScript stack that never actually types anything isn't worth the name.

**Mocking** — same manual mock as the plain-JS stacks, ported to TS (all 4 methods — a mock missing
`put`/`delete` breaks any test that exercises an update or delete flow):
```ts
// src/__mocks__/axios.ts
export default {
  get: jest.fn(() => Promise.resolve({ data: {} })),
  post: jest.fn(() => Promise.resolve({ data: {} })),
  put: jest.fn(() => Promise.resolve({ data: {} })),
  delete: jest.fn(() => Promise.resolve({ data: {} })),
};
```
Activated with plain `jest.mock('axios');` right after `import axios from 'axios';` — never
`jest.mock('axios', () => axios)` or any factory referencing `axios` itself (reads the out-of-scope
import and fails to load the suite).

**CSS imports live ONLY in `src/index.tsx`.** Never `import './X.css'` inside `App.tsx` or any
component — jest cannot parse CSS and the whole suite fails to load.

**Mandatory wiring assertions (make the axios wiring provable — a non-wired solution MUST fail).**
Static "renders an input and a button" tests are banned. For every view the hidden suite MUST
include:
- **List/read view:** queue a `mockResolvedValueOnce` with a known item, then assert BOTH
  `expect(axios.get).toHaveBeenCalledWith(expect.stringContaining('/<path>'))` AND that the item's
  field text renders (`await screen.findByText('<known value>')`).
- **Create view:** fill the form, submit, then assert `expect(axios.post).toHaveBeenCalledWith(...,
  <expected payload>)` AND that the new item appears after the refetch.

**Frontend test mock accounting.** `beforeEach` must call `jest.resetAllMocks()` and re-establish
default resolved values for get/post/put/delete. Each test queues exactly as many
`mockResolvedValueOnce` responses as the component's flow actually performs — count the mount fetch
AND every re-fetch after a create/update/delete (components reload their list even after a FAILED
mutation).

**No orphan endpoints.** Every documented `api_contract` entry needs a page (wired into routes and
navbar) that exercises it. Give every interactive element a stable accessible name (aria-label,
distinct button text). Components must render an explicit error state when a request fails and an
explicit empty state ("No X found.") when a list is empty — tests pin both.

**Difficulty tiers** (frontend-only — there is no backend to defer logic to):
- Easy: 3–4 simple pages/components, no route parameters, purely local component state (no
  cross-component derived data).
- Medium: 6–7 components with parameterized routes, at least one derived/computed value shown in
  the UI (a running total, a filtered/sorted view) computed client-side from fetched data.
- Hard: a view that combines data from 2+ documented `api_contract` endpoints into one derived
  display (e.g. a dashboard aggregating two list endpoints), and/or client-side validation logic
  deep enough that a shortcut implementation (no real validation, no real derived computation)
  demonstrably fails multiple hidden tests — the frontend-only equivalent of the backend
  "logic-complexity" requirement, since there is no backend here to hold it.

**Stub convention** — identical to the plain-JS React rules: only the axios call inside a
fetch/mutate helper is stubbed (a comment describing the contract, no real body); everything that
calls the helper and renders its result (mount-fetch, form wiring, loading/error/empty states) is
fully wired in BOTH skeleton and solution — a skeleton that does not render, does not accept input,
or has non-functional state is invalid.

**Problem statement template deviation (no backend to document).** The shared template's
`Technical specifications` section assumes a backend: omit the `Backend:` line entirely (keep only
`- Frontend: React + TypeScript` and `- Database: none`), and under `Ports` list only
`- Frontend: 5000` (no backend port line). The `Database model parameters` bullet list still
appears — describe the shape of the data the frontend renders/manages (the design's entities),
since that's what the components are built around, even though nothing persists it. The `Tasks`
section documents the design's `api_contract` (method, URL, request/response shape, status codes)
exactly as if calling a real backend, worded as the contract the frontend code must call — never
mention that no backend is actually shipped; from the candidate's perspective this is simply the
API they're integrating against.
"""

_ANGULAR_PLAYBOOK = """
## Playbook: Angular (frontend-only — no backend is generated for this stack)

**This stack ships frontend code only** — same framing as React + TypeScript above: the design's
`api_contract` is documented in the problem statement, but no `backend/` directory, server code, or
database is ever generated. Medium/Hard use `HttpClientTestingModule`/`HttpTestingController` to
mock the HTTP layer in every test, so nothing needs to actually be running.

**Fixed test file naming (every difficulty) — do NOT vary this by tier:**
```
src/app/main-test.spec.ts      (full/hidden test suite)
src/app/sample-test.spec.ts    (visible subset — strict subset of main-test.spec.ts)
```
Always these two names at this exact path, regardless of what the "interesting" file is (a
component at Easy, a service at Medium/Hard). This is a deliberate simplification: the reference
material names its hidden suite differently per project (a dedicated `main-test.spec.ts` in one,
the service's own `*.service.spec.ts` in another) — that inconsistency doesn't work when the
grading runner needs one fixed glob per difficulty across every generated question, so every
generated Angular project uses these two names, full stop.

**File structure — Easy tier (no HTTP, no backend, one exercise component):**
```
frontend/
  angular.json, karma.conf.js, package.json
  tsconfig.json, tsconfig.app.json, tsconfig.spec.json
  src/
    index.html, main.ts, polyfills.ts, styles.css, test.ts, favicon.ico
    environments/environment.ts, environment.prod.ts
    assets/.gitkeep
    app/
      app.module.ts, app-routing.module.ts
      app.component.ts / .html / .css
      main-test.spec.ts, sample-test.spec.ts
      <feature>/
        <feature>.component.ts / .html / .css     <- THE exercise file, all logic stubbed
```

**File structure — Medium/Hard tier (service layer + HttpClient + routing + Angular Material):**
```
frontend/
  angular.json, karma.conf.js, package.json
  tsconfig.json, tsconfig.app.json, tsconfig.spec.json
  src/
    index.html, main.ts, polyfills.ts, styles.css, test.ts, favicon.ico
    environments/environment.ts, environment.prod.ts
    app/
      app.module.ts, app-routing.module.ts, material-module.ts
      app.component.ts / .html / .css
      <feature>.service.ts        <- THE central exercise file, every HTTP method stubbed
      main-test.spec.ts, sample-test.spec.ts    (test the service, per the fixed naming above)
      components/
        navbar/       navbar.component.ts/.html/.css        (complete, no stub — pure UI chrome)
        <list-view>/  <list-view>.component.ts/.html/.css   <- exercise (calls the service)
        <detail-view>/<detail-view>.component.ts/.html/.css <- exercise (calls the service)
        <create-view>/<create-view>.component.ts/.html/.css <- exercise (calls the service)
```

**package.json — Easy tier** (Angular 11, no Material, matching the reference verbatim):
```json
{
  "scripts": {
    "ng": "ng",
    "start": "ng serve --port 5000 --host 0.0.0.0 --disable-host-check",
    "build": "ng build",
    "test": "ng test",
    "sample_tests": "ng test --include='**/sample-test.spec.ts'",
    "main_tests": "ng test --include='**/main-test.spec.ts'"
  },
  "dependencies": {
    "@angular/animations": "11.2.12", "@angular/common": "~11.2.12",
    "@angular/compiler": "~11.2.12", "@angular/core": "~11.2.12",
    "@angular/forms": "~11.2.12", "@angular/platform-browser": "~11.2.12",
    "@angular/platform-browser-dynamic": "~11.2.12", "@angular/router": "~11.2.12",
    "bootstrap": "^5.1.3", "jquery": "^3.6.0",
    "karma-junit-reporter": "^2.0.1", "karma-mocha-reporter": "^2.2.5",
    "rxjs": "~6.6.0", "tslib": "^2.0.0", "zone.js": "~0.11.3"
  },
  "devDependencies": {
    "@angular-devkit/build-angular": "~0.1102.11", "@angular/cli": "~11.2.11",
    "@angular/compiler-cli": "~11.2.12", "@types/jasmine": "~3.6.0", "@types/node": "^12.11.1",
    "codelyzer": "^6.0.0", "jasmine-core": "^5.1.1", "jasmine-spec-reporter": "~5.0.0",
    "karma": "~6.1.0", "karma-chrome-launcher": "~3.1.0", "karma-coverage": "~2.0.3",
    "karma-jasmine": "~4.0.0", "karma-jasmine-html-reporter": "^1.5.0",
    "ts-node": "~8.3.0", "tslint": "~6.1.0", "typescript": "~4.1.5"
  }
}
```

**package.json — Medium/Hard tier** (Angular 12 + Material/CDK/flex-layout/ng-bootstrap, matching
the reference verbatim):
```json
{
  "scripts": {
    "ng": "ng",
    "start": "ng serve --host 0.0.0.0 --port 5000 --disable-host-check",
    "build": "ng build",
    "test": "ng test",
    "sample_tests": "ng test --include='**/sample-test.spec.ts'",
    "main_tests": "ng test --include='**/main-test.spec.ts'"
  },
  "dependencies": {
    "@angular/animations": "~12.2.0", "@angular/cdk": "^12.2.9", "@angular/common": "~12.2.0",
    "@angular/compiler": "~12.2.0", "@angular/core": "~12.2.0",
    "@angular/flex-layout": "^12.0.0-beta.35", "@angular/forms": "~12.2.0",
    "@angular/localize": "~12.2.0", "@angular/material": "^12.2.9",
    "@angular/platform-browser": "~12.2.0", "@angular/platform-browser-dynamic": "~12.2.0",
    "@angular/router": "~12.2.0", "@ng-bootstrap/ng-bootstrap": "^10.0.0", "bootstrap": "^4.5.0",
    "karma-junit-reporter": "^2.0.1", "rxjs": "~6.6.0", "tslib": "^2.3.0", "zone.js": "~0.11.4"
  },
  "devDependencies": {
    "@angular-devkit/build-angular": "~12.2.6", "@angular/cli": "~12.2.6",
    "@angular/compiler-cli": "~12.2.0", "@types/jasmine": "~3.8.0", "@types/node": "^12.11.1",
    "jasmine-core": "^5.1.1", "karma": "~6.3.0", "karma-chrome-launcher": "~3.1.0",
    "karma-coverage": "~2.0.3", "karma-jasmine": "~4.0.0", "karma-jasmine-html-reporter": "~1.7.0",
    "typescript": "~4.3.5"
  }
}
```
Angular version is a difficulty-tier signal, not a free choice — never mix an Easy-tier component
into a Medium/Hard Angular-12 project or vice versa.

**karma.conf.js — copy verbatim, identical at every tier** (the load-bearing headless-CI pattern:
`ChromeNoSandboxHeadless` custom launcher, `singleRun: true`, `reporters: ['junit']`):
```js
module.exports = function (config) {
  config.set({
    basePath: '',
    frameworks: ['jasmine', '@angular-devkit/build-angular'],
    plugins: [
      require('karma-jasmine'), require('karma-chrome-launcher'),
      require('karma-jasmine-html-reporter'), require('karma-coverage'),
      require('karma-junit-reporter'), require('@angular-devkit/build-angular/plugins/karma')
    ],
    client: { captureConsole: true, jasmine: {}, clearContext: false },
    jasmineHtmlReporter: { suppressAll: true },
    coverageReporter: {
      dir: require('path').join(__dirname, './coverage/frontend'), subdir: '.',
      reporters: [{ type: 'html' }, { type: 'text-summary' }]
    },
    reporters: ['junit'],
    port: 9876,
    colors: true,
    logLevel: config.LOG_INFO,
    autoWatch: true,
    browsers: ['ChromeNoSandboxHeadless'],
    singleRun: true,
    restartOnFileChange: false,
    customLaunchers: { ChromeNoSandboxHeadless: { base: 'ChromeHeadless', flags: ['--no-sandbox'] } },
    junitReporter: {
      outputDir: '', outputFile: 'junit.xml', suite: '', useBrowserName: false,
      nameFormatter: undefined, classNameFormatter: undefined, properties: {}, xmlVersion: null
    },
    browserConsoleLogOptions: { level: 'log' },
  });
};
```
This writes `junit.xml` at the frontend project root on every run — that's what the grading runner
reads, not stdout.

**angular.json `test` builder block — copy verbatim, identical at every tier:**
```json
"test": {
  "builder": "@angular-devkit/build-angular:karma",
  "options": {
    "main": "src/test.ts",
    "polyfills": "src/polyfills.ts",
    "tsConfig": "tsconfig.spec.json",
    "karmaConfig": "karma.conf.js",
    "assets": ["src/favicon.ico", "src/assets"],
    "styles": ["src/styles.css"],
    "scripts": []
  }
}
```
Medium/Hard additionally prepends the Material theme + Bootstrap CSS into `styles` for both `build`
and `test` (e.g. `"node_modules/bootstrap/dist/css/bootstrap.min.css"`,
`"@angular/material/prebuilt-themes/indigo-pink.css"`).

**tsconfig.json / tsconfig.app.json / tsconfig.spec.json — one fixed template, identical at every
tier** (`target: es2017`, `module: es2020`, `strict: true`, `strictTemplates: true`).

**Service layer (Medium/Hard) — the Angular analogue of `Constants.ts`/`memory.service.ts`
centralizes every `HttpClient` call; components never call `HttpClient` directly, they inject the
service.** Fix the one bug the reference has: the service must actually consume
`environment.appRoot` rather than recomputing the backend URL itself — one source of truth, not two
formulas that happen to match:
```ts
// src/environments/environment.ts
export const environment = {
  production: false,
  appRoot: 'http://localhost:8000/'   // HE-IDE line commented out below, same convention as Constants.ts
  // appRoot: 'https://' + window.location.host + '/' + window.location.pathname.split('/')[1] + '.backend/'
};

// src/app/<feature>.service.ts
@Injectable({ providedIn: 'root' })
export class <Feature>Service {
  constructor(private http: HttpClient) {}

  get<Items>(): Observable<any> {
    /*
    Complete the following code to get the list of <items> from the backend.
    GET <environment.appRoot><resource> — return an Observable of the response body.
    */
    return of([]);
  }
  // ... one method per api_contract endpoint, same stub shape, each returning a type-correct
  // no-op (of([]), of({}), of(void 0)) so the file still compiles as shipped.
}
```
Components inject the service and call it from `ngOnInit`/form handlers — never `HttpClient`
directly. Every stubbed service method: a `/* Complete the following code to ... */` comment
stating the exact contract (method, path, request/response shape) + a type-correct `of(...)`
placeholder body.

**Easy tier stub convention** (no HTTP, no comments needed — the component's own template + spec
assertions fully pin the required behavior, matching the reference exactly): empty method bodies,
e.g. `increment() {}`.

**HTTP mocking pattern (Medium/Hard) — copy this shape for every service spec:**
```ts
import { TestBed } from '@angular/core/testing';
import { HttpClientTestingModule, HttpTestingController } from '@angular/common/http/testing';
import { <Feature>Service } from './<feature>.service';
import { environment } from '../environments/environment';

describe('<Feature>Service', () => {
  let service: <Feature>Service;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ imports: [HttpClientTestingModule], providers: [<Feature>Service] });
    service = TestBed.inject(<Feature>Service);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => { httpMock.verify(); });

  it('gets the list', () => {
    const dummy = [{ id: 1, name: 'test' }];
    service.get<Items>().subscribe((res) => expect(res).toEqual(dummy));
    const req = httpMock.expectOne(environment.appRoot + '<resource>');
    expect(req.request.method).toBe('GET');
    req.flush(dummy);
  });
});
```
`sample-test.spec.ts` is a strict subset of `main-test.spec.ts` (fewer `it()` blocks, same
`describe`/setup shape). Component specs (list/detail/create views) stay CLI-boilerplate-only
(`TestBed.configureTestingModule` + `fixture.detectChanges()`, no assertions) — they exist to keep
the component compiling, they are never the graded suite.

**Mandatory wiring assertions (Medium/Hard) — a non-wired solution MUST fail.** For every view the
hidden suite must assert BOTH `httpMock.expectOne(...)` was hit with the right method/URL AND that
the flushed data actually renders (`fixture.detectChanges()` then query the DOM for the known
value) — never a bare "component creates successfully" test.

**Async test timeouts.** Jasmine's default timeout is short; any test awaiting more than one
`fixture.whenStable()`/`fixture.detectChanges()` round trip after an async operation should raise
`jasmine.DEFAULT_TIMEOUT_INTERVAL` at the top of the spec file rather than risk a spurious timeout
failure unrelated to candidate correctness.

**Host prerequisite — Chrome must be installed.** Karma's `ChromeHeadless` launcher needs a real
Chrome binary; this is a pipeline-host requirement (not npm-installable), separate from the
generated project itself.

**Difficulty tiers:**
- Easy: 1 component, pure synchronous logic (counters, calculators, toggles), no HTTP, no service
  layer, no routing (`Routes = []`).
- Medium: a service layer + `HttpClient`, 3–4 components, basic routing (2–3 routes, at least one
  with a path param), one derived/computed value shown in the UI.
- Hard: adds Angular Material components, more routes with path params, and either a view
  combining data from 2+ documented `api_contract` endpoints, or client-side logic deep enough that
  a shortcut implementation demonstrably fails multiple hidden tests — same frontend-only
  logic-complexity framing as the React + TypeScript playbook above.

**Problem statement template deviation** — same as React + TypeScript: omit the `Backend:` line
and the backend `Ports` line; `Frontend: Angular`, `Ports: Frontend: 5000` only. The `Tasks` section
documents the design's `api_contract` as the contract the service layer must call.
"""

_SPRING_BOOT_PLAYBOOK = """
## Playbook: Spring Boot (mirrors the HackerEarth Spring Boot references)

**File structure — one Maven module, at every difficulty:**
```
backend/
  mvnw, mvnw.cmd, pom.xml
  src/main/java/com/hackerearth/fullstack/backend/
    BackendApplication.java
    model/<Entity>.java                (+ enum types where needed)
    repository/<Entity>Repository.java
    controller/<Entity>Controller.java
    exception/CustomException.java
    exception/GlobalExceptionHandler.java
  src/main/resources/
    application.properties
    static/index.html
  src/test/java/com/hackerearth/fullstack/backend/
    mainTest.java        (full/hidden suite)
    sampleTest.java       (visible subset)
```
`mvnw`/`mvnw.cmd` copied verbatim (standard Apache Maven Wrapper — same "copy the build tool
wrapper verbatim" pattern the Node stacks already use for `package.json`). Do NOT write a
`db.sqlite3`/`.db` file — MySQL is a real server; schema is (re)created every boot by
`ddl-auto=create`.

**pom.xml — one fixed pin set, every tier** (the reference material has two projects with drifting
Boot/Java versions and one explicit version-override mismatch — this playbook fixes on ONE clean
set instead of carrying that drift forward):
```xml
<parent>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-parent</artifactId>
  <version>2.7.18</version>
</parent>
<properties><java.version>11</java.version></properties>
<dependencies>
  <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-web</artifactId></dependency>
  <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-data-jpa</artifactId></dependency>
  <dependency><groupId>mysql</groupId><artifactId>mysql-connector-java</artifactId><scope>runtime</scope></dependency>
  <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-devtools</artifactId><scope>runtime</scope><optional>true</optional></dependency>
  <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-test</artifactId><scope>test</scope></dependency>
</dependencies>
<build>
  <plugins>
    <plugin><groupId>org.springframework.boot</groupId><artifactId>spring-boot-maven-plugin</artifactId></plugin>
  </plugins>
</build>
```
group/artifact stays `com.hackerearth.fullstack:backend:0.0.1-SNAPSHOT`, matching the reference.

**application.properties — one fixed block, every tier:**
```properties
spring.datasource.url=jdbc:mysql://localhost:3306/hackerearth_db
spring.datasource.username=root
spring.datasource.password=root
spring.datasource.driver-class-name=com.mysql.cj.jdbc.Driver

spring.jpa.database-platform=org.hibernate.dialect.MySQL8Dialect
spring.jpa.hibernate.ddl-auto=create

server.port=8000
server.address=0.0.0.0

spring.devtools.restart.enabled=true
spring.devtools.livereload.enabled=true
```
Port **8000**, not Spring's 8080 default — matches every other stack's port convention. The
pipeline's own test runner overrides `spring.datasource.url` to a throwaway per-run database via a
`-Dspring.datasource.url=...` system property when it executes suites (so concurrent validations
against one shared MySQL instance never stomp on each other's schema) — write the fixed
`hackerearth_db` name above regardless; it's what the shipped/running app uses outside the runner.

**BackendApplication.java** — seeds 3–5 rows per entity via a `CommandLineRunner` bean (the Spring
Boot idiom for the universal seed-data rule — fully implemented, never stubbed):
```java
@SpringBootApplication
public class BackendApplication {
    public static void main(String[] args) { SpringApplication.run(BackendApplication.class, args); }

    @Bean
    public CommandLineRunner seed(<Entity>Repository repo) {
        return args -> {
            repo.save(new <Entity>(...));   // 3-5 rows per entity, matching the design's seed_plan
        };
    }
}
```

**Model classes** — `@Entity`, `@Id` `@GeneratedValue(strategy = GenerationType.IDENTITY)`,
`@Enumerated(EnumType.STRING)` for any enum field, an explicit no-arg constructor + an all-args
constructor, getters/setters for every field (never Lombok — neither reference uses it, keep the
dependency list minimal). Use `javax.persistence.*` (pre-Jakarta namespace — correct for Boot 2.x).

**Repository classes** — `extends JpaRepository<Entity, Long>`. Plain CRUD needs no custom methods
at all (`JpaRepository` already provides them). For a query-shaped requirement (filter by 2+
fields, sort, aggregate), declare a custom method with an explicit `@Query` JPQL string — and if
that query IS the exercise for a Medium/Hard question, the stub is the `@Query` string itself (a
deliberately incomplete JPQL, e.g. `"SELECT e FROM Event e"`, with a `// Write the JPQL to ...`
comment above it), not the method body (Spring Data generates the implementation from the
annotation) — this is the one Spring-specific stub location with no analogue in any other stack's
playbook.

**Controller classes** — `@RestController`, a resource-specific base path (e.g. `@RequestMapping
"/students"`), every endpoint's full Spring MVC signature already written
(`@GetMapping`/`@PostMapping`/`@PutMapping`/`@DeleteMapping`, `@PathVariable`/`@RequestBody` ALWAYS
explicit — the reference's implicit-binding controller is a `-parameters` compiler-flag footgun,
do not repeat it), return type the real domain class. Stub body is `return null;` (or nothing, for
`void`) with a `// Write code to ...` comment above stating the exact contract — identical shape to
every other stack's stub convention, just in Java:
```java
@GetMapping("/{id}")
public Student getStudentById(@PathVariable Long id) {
    // Write code to get student by id, or throw CustomException("Student not found", 404) if missing
    return null;
}
```
A literal `GET /` → `index()` returning the string `"index.html"` is infrastructure (present,
unstubbed, in every generated project) — not a real view resolution, just a fixed marker route;
never make a candidate implement it.

**Exception handling — a real gap in the reference material, filled here, not skipped.** Neither
reference project actually wires `CustomException` to an HTTP response despite constructing it with
a status code — this playbook completes that wiring so the platform's universal error-format rule
(`{"error": "<message>"}`, exact status code) is actually enforceable and testable for this stack:
```java
// exception/CustomException.java — fully implemented infra, never stubbed
public class CustomException extends RuntimeException {
    private final int status;
    public CustomException(String message, int status) { super(message); this.status = status; }
    public int getStatus() { return status; }
}

// exception/GlobalExceptionHandler.java — fully implemented infra, never stubbed
@RestControllerAdvice
public class GlobalExceptionHandler {
    @ExceptionHandler(CustomException.class)
    public ResponseEntity<Map<String, String>> handle(CustomException ex) {
        return ResponseEntity.status(ex.getStatus()).body(Map.of("error", ex.getMessage()));
    }
}
```
Use `RuntimeException` (unchecked), not the reference's checked `Exception` subclass — an unchecked
exception needs no `throws` clause on every controller method signature. Controllers `throw new
CustomException("<message>", 404)` etc. per the design's `api_contract` status-code table.

**Tests — JUnit 5 + MockMvc over real HTTP, NOT direct controller-method calls.** The reference
tests skip HTTP entirely (`@Autowired` the controller, call its Java methods directly, assert only
on the returned POJO) — this playbook does not repeat that, because it would make the
exception-handling above (and the universal status-code/error-message contract every other stack
is tested against) unverifiable:
```java
@SpringBootTest
@AutoConfigureMockMvc
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
public class mainTest {
    @Autowired private MockMvc mockMvc;
    @Autowired private <Entity>Repository repository;
    @Autowired private ObjectMapper objectMapper;

    @BeforeEach void setUp() { /* seed rows this suite needs via the repository */ }
    @AfterEach void tearDown() { repository.deleteAll(); }

    @Test void testGetById() throws Exception {
        mockMvc.perform(get("/students/{id}", existing.getId()))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.name").value("John Doe"));
    }
}
```
`sampleTest.java` is a strict subset of `mainTest.java` (same setup/teardown shape, fewer `@Test`
methods) — same convention as every other stack. Every write endpoint gets at least one negative
test asserting the exact status code AND `$.error` message from the design's `api_contract`.

**Difficulty tiers.**
- Easy: 1 entity, 0 relationships, a plain `JpaRepository` (no custom `@Query`), 5 full-CRUD
  endpoints, boundary validation via `CustomException`/400 (empty strings, non-positive
  quantities/amounts rejected with a specific message).
- Medium: 3+ entities with real `@ManyToOne`/`@OneToMany` relationships, at least one custom
  `@Query` method backing a filter/aggregate endpoint, one derived/computed field.
- Hard: foreign-key-existence checks on writes (404 via `CustomException` if a referenced parent id
  doesn't exist), a required logic-complexity item from the universal rules implemented across the
  entity graph, full CRUD completeness on every route.
"""

_SPRING_PLAYBOOK = """
## Playbook: Spring (classic, DAO-only — no REST/HTTP layer at all, no database)

**This stack has no HTTP layer and no real database** — mirrors the Hibernate/Mockito reference
exactly: candidates implement DAO methods, tests mock the Hibernate `Session` and verify the DAO
called it correctly, and `Main.java` is a bare console entry point the grading Makefile never even
touches. (The alternative JDBC-against-real-MySQL reference flavor is NOT used here — the
Mockito/no-database flavor is the one this playbook is built on, per the decision for this batch
of stacks.)

**File structure — one Maven module, at every difficulty:**
```
backend/
  Makefile, pom.xml
  src/main/resources/applicationContext.xml
  src/main/java/com/he/sampleApplication/
    Main.java
    model/<Entity>.java
    dao/<Entity>DAO.java
  src/test/java/com/he/sampleApplication/
    main/mainTest.java        (full/hidden suite)
    sample/sampleTest.java     (visible subset)
```

**Makefile — copy verbatim, every tier** (this is the actual grading contract — more load-bearing
than `Main.java`, which it never touches):
```makefile
install:
	mvn clean install -DskipTests=true
run:
	mvn clean test -Dtest=sampleTest
submit:
	mvn clean test -Dtest=mainTest
```

**pom.xml — one fixed pin set:**
```xml
<properties>
  <maven.compiler.source>11</maven.compiler.source>
  <maven.compiler.target>11</maven.compiler.target>
</properties>
<dependencies>
  <dependency><groupId>org.springframework</groupId><artifactId>spring-context</artifactId><version>5.3.34</version></dependency>
  <dependency><groupId>org.springframework</groupId><artifactId>spring-orm</artifactId><version>5.3.34</version></dependency>
  <dependency><groupId>org.springframework</groupId><artifactId>spring-tx</artifactId><version>5.3.34</version></dependency>
  <dependency><groupId>javax.persistence</groupId><artifactId>javax.persistence-api</artifactId><version>2.2</version></dependency>
  <dependency><groupId>org.hibernate</groupId><artifactId>hibernate-core</artifactId><version>5.6.4.Final</version></dependency>
  <dependency><groupId>org.springframework</groupId><artifactId>spring-test</artifactId><version>5.3.23</version><scope>test</scope></dependency>
  <dependency><groupId>junit</groupId><artifactId>junit</artifactId><version>4.13.2</version><scope>test</scope></dependency>
  <dependency><groupId>org.mockito</groupId><artifactId>mockito-core</artifactId><version>3.12.4</version><scope>test</scope></dependency>
</dependencies>
```
No `spring-boot-maven-plugin`, no compiler/surefire plugin overrides needed — the reference's
inclusion of an inert `spring-boot-maven-plugin` (with no `@SpringBootApplication` anywhere) is a
vestige of copy-pasting from a Boot template; don't repeat it here, this is deliberately non-Boot
classic Spring.

**applicationContext.xml** — classic Spring XML bean wiring, no real DataSource (there is no
database in this stack):
```xml
<context:annotation-config/>
<context:component-scan base-package="com.he.sampleApplication"/>
<bean id="sessionFactory" class="org.springframework.orm.hibernate5.LocalSessionFactoryBean">
  <property name="packagesToScan" value="com.he.sampleApplication.model"/>
  <property name="hibernateProperties">
    <props><prop key="hibernate.hbm2ddl.auto">update</prop></props>
  </property>
</bean>
<tx:annotation-driven/>
```
This bean wiring exists so the class compiles and `Main.java` can boot a context — the DAO's real
behavior is entirely exercised through the Mockito tests below, which never touch this XML at all.

**Model classes** — JPA-annotated (`@Entity`, `@Id` `@GeneratedValue(strategy = GenerationType.AUTO)`),
a no-arg constructor + an all-fields constructor, getters/setters, `toString()`. Fully implemented,
never stubbed.

**DAO classes** — `@Repository`, `@Autowired private SessionFactory sessionFactory;` (field
injection only — do not also add a constructor injecting the same dependency, a redundancy the
reference has). Every method `@Transactional` (`readOnly = true` for pure reads). Stub body:
```java
@Transactional(readOnly = true)
public List<Course> getCoursesWithCreditsGreaterThan(int credits) {
    // Complete the function to return all courses with credits greater than the given value
    return null;
}
```
One-line `// Complete the function to ...` comment, `return null;`/`return;` — no multi-line
contract block needed (the DAO method signature + the Mockito test's stubbed
`session.createQuery(...)` expectations fully specify the required call shape).

**Main.java** — loads `applicationContext.xml` via `ClassPathXmlApplicationContext`, fetches the
DAO bean(s), calls a few methods, prints results, closes the context. Fully implemented, never
exercised by the Makefile — purely a manual smoke-test entry point.

**Tests — pure Mockito, no Spring context, no database.** `@RunWith(MockitoJUnitRunner.class)`,
`@Mock SessionFactory sessionFactory`, `@Mock Session session`, `@InjectMocks <Entity>DAO dao`.
`@Before` stubs `sessionFactory.getCurrentSession()` to return the mocked `session`. Tests stub
`session.createQuery(...)`/`session.find(...)` return values and `verify(session).saveOrUpdate(...)`
/`verify(session).delete(...)` for writes — the test dictates the DAO's required internal call
shape, not just its return value:
```java
@RunWith(MockitoJUnitRunner.class)
public class mainTest {
    @Mock private SessionFactory sessionFactory;
    @Mock private Session session;
    @InjectMocks private CourseDAO courseDAO;

    @Before public void setUp() { when(sessionFactory.getCurrentSession()).thenReturn(session); }

    @Test public void testGetCoursesWithCreditsGreaterThan() {
        Query<Course> query = mock(Query.class);
        when(session.createQuery(anyString(), eq(Course.class))).thenReturn(query);
        when(query.setParameter(anyString(), any())).thenReturn(query);
        when(query.getResultList()).thenReturn(List.of(new Course("Algorithms", "...", 4)));

        List<Course> result = courseDAO.getCoursesWithCreditsGreaterThan(3);

        assertEquals(1, result.size());
    }
}
```
`sampleTest.java` is a strict subset of `mainTest.java` — JUnit 4 (`org.junit`), not JUnit 5, unlike
the Spring Boot playbook above (matches the reference exactly; this is classic Spring's own
convention, not a typo).

**Difficulty tiers** (no HTTP, no DB — complexity comes entirely from the DAO's query/aggregation
logic and how many DAO methods/entities exist):
- Easy: 1 entity, 3–4 DAO methods (create-or-update, find-by-id, list-all, delete), each a single
  Hibernate call with no filtering logic.
- Medium: 2 entities (a relationship between them), 5+ DAO methods across both DAOs, at least one
  method requiring a real HQL filter/join (not just a `find`/`saveOrUpdate` passthrough).
- Hard: a DAO method requiring aggregation (count, average, top-N) or a multi-step operation across
  both entities' DAOs, with a defined tie-break/ordering rule — a naive implementation with no real
  HQL logic must fail the corresponding hidden test.

**Problem statement template deviation** — no HTTP endpoints exist in this stack at all. Replace
the `Tasks` section's endpoint-bullet framing with `Complete the following methods in
<Entity>DAO.java:` followed by one bullet per stubbed DAO method (method signature, what it must
return, any ordering/filtering rule) instead of the method/URL/status-code bullet shape every
HTTP-based stack uses. Omit the `Ports` subsection entirely (nothing listens on a port). Under
`Tech stack`, list `Backend: Spring (classic, DAO layer)`, `Database: none — the Hibernate Session
is mocked in tests`.
"""

STACK_PLAYBOOKS = {
    "flask-sqlite3": _FLASK_PLAYBOOK,
    "nodejs-sqlite3": _NODEJS_PLAYBOOK,
    "fastapi-sqlite3": _FASTAPI_PLAYBOOK,
    "django-sqlite3": _DJANGO_PLAYBOOK,
    "reactjs-fastapi-sqlite3": (
        _FASTAPI_PLAYBOOK
        + "\n**This is the React + FastAPI stack.** The backend follows the playbook above exactly"
        " (one `main.py` under `backend/`), plus `CORSMiddleware(allow_origins=[\"*\"])` added to"
        " the same file.\n" + _REACT_FRONTEND
    ),
    "reactjs-django-sqlite3": (
        _DJANGO_PLAYBOOK + _REACT_DJANGO_BACKEND + _REACT_FRONTEND
    ),
    "reactjs-flask-sqlite3": (
        _FLASK_PLAYBOOK + _REACT_FLASK_BACKEND + _REACT_FRONTEND
    ),
    "reactts": _REACT_TS_PLAYBOOK,
    "angular": _ANGULAR_PLAYBOOK,
    "springboot": _SPRING_BOOT_PLAYBOOK,
    "spring": _SPRING_PLAYBOOK,
}
