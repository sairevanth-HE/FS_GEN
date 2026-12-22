# Platform v2 project format (shared by every `Format: v2` stack)

Source of truth: the eight HackerEarth setter v2 reference questions 41676 to 41683
(`app.hackerearth.com/setter/app/saikiran/fullstack/<id>`: React + Node, FastAPI, Spring Boot, Go,
.NET, PHP, Rails, and Flutter), downloaded and run on 2026-12-16. A stack file whose header says
`Format: v2` follows THIS file for everything below, and SKILL.md only for the workflow, the
4-subagent ceiling, the Design/Solution/Parity/Execute stages and the "ask before assuming" rules.
Where this file and SKILL.md disagree, this file wins for v2 stacks.

## 1. The question model: an existing app with tickets

A v2 question is **brownfield**: the candidate receives a small, working app (it boots, lists its
seed data, and its existing endpoints and screens work) plus a set of numbered **tickets**. Each
ticket is either a missing feature (a stubbed function or component) or a **planted bug** in
already-written code.

- Ticket ids: a 3-letter project prefix plus a 3-digit number, sequential per question, the
  hundreds digit unique to the question (`RSV-201`..`RSV-206`, `EXP-201`.., `CLN-501`..). Backend
  tickets come first, then frontend tickets.
- Feature tickets: the stubbed function carries `TODO(<ID>): <one line on what it returns>. Rules in
  the question description.` (or `The acceptance criteria are in the question description.` for a
  component). The full rules live ONLY in the problem statement, never in the stub.
- Bug tickets: NO TODO marker. The bug is a plausible, single-site defect in existing code (an
  off-by-one bound such as `<=` where `<` is meant, a case-sensitive comparison that must be
  normalised, a string sort of ISO times with offsets, a missing validation, a page offset off by
  one). The statement describes the symptom and the correct behaviour, never the line.
- Tickets may depend on each other; say so in the statement ("XXX-502 and XXX-503 depend on XXX-501").

Tier shape (the eight references are all Hard; Easy and Medium are scaled down from them):

| | Easy | Medium | Hard |
|---|---|---|---|
| Tickets (bug tickets count toward these totals) | 3 (2 backend, 1 frontend), 0 or 1 bug | 4 or 5 (at least 1 frontend), exactly 1 bug | 6 (3 or 4 backend, 2 or 3 frontend), at least 1 bug per half |
| Hidden tests, backend (or Flutter logic) | 10 | 16 | 24 (references: 23 to 25) |
| Hidden tests, frontend (or Flutter widgets) | 8 | 12 | 20 (references: 16 to 23) |
| Sample tests per half | 1 to 2 | 2 to 3 | 2 to 5 (references: 1 to 5) |
| Logic-complexity items (SKILL.md Section 6 list) | none | 1 | 2+, on different tickets |

Flutter has one half: hidden 18 (12 logic + 6 widget) / 26 (16 + 10) / 34 (24 + 10, as the reference).
The sample counts above replace SKILL.md gate 3 (a quarter to a third) for v2.

## 2. Project layout

One project folder, named with the kebab-case domain (`event-rsvp`, `team-expenses`), holding:

```
<project>/
  README.md                 # section 4
  backend/                  # the stack file gives the exact tree
    tests/                  # hidden suite (Rails: spec/, Spring: src/test/java/tests/)
    sample_tests/           # sample suite (Rails: sample_spec/, Spring: src/test/java/sample_tests/)
  frontend/                 # _shared/react-vite-frontend.md
    tests/
    sample_tests/
```

Flutter is a single half: `<project>/app/` with `test/` (hidden) and `sample_test/` (sample).

Rules:
- Both suites ship INSIDE the project, in both trees (the references ship them). The statement never
  names the hidden folder.
- Hidden tests build their own store with fixed dates well away from the seed's (for example in
  2030), so a seed row dated relative to today never lands on a date a test asserts.
- No database, no ORM, no migrations: data lives in an in-memory store class seeded with 3 to 5
  realistic rows per entity (`store.ts`, `store.py`, `Library.java`, `store.go`, `Schedule.cs`,
  `TicketStore.php` (a JSON file in the temp dir, because `php -S` is one process per request),
  `Space` (Rails)). The store is infrastructure: complete, no TODO.
- Seed rows must show the app honestly on any day it is run: rows meant to be expired, overdue or past
  use fixed past dates (or an offset from "now"), never a date that is still in the future.
- The solution tree removes the `TODO(<ID>)` markers of the tickets it implements.
- Time-dependent rules read "now" from an injectable clock (Spring `Clock` bean, .NET
  `TimeProvider`, a `now` argument in PHP, Go `store.SetClock`, a fixed date in Flutter tests) and tests
  pin it, in India time (`Asia/Kolkata`, `+05:30`). Money is integer paise or whole rupees, never
  floats in the logic.
- The app is built so tests need no running server: every backend exposes a factory the tests call
  in-process (`buildApp()`, `create_app()`, `@SpringBootTest` + MockMvc, `NewServer(NewStore())` in
  `httptest`, `TestApp.StartAsync()`, `App::create()` / pure classes, Rails request specs).
- `GET /api/health` returning `{"status": "ok"}` exists in every backend.
- No CORS anywhere: the Vite dev server proxies `/api` to port 8000 (Rails keeps its generated,
  fully commented-out `cors.rb`).
- Response conventions follow the references, not SKILL.md Section 4: errors are
  `{"error": "<message>"}`, except FastAPI, where every error is an `HTTPException` and so
  `{"detail": ...}` (see `reactjs-fastapi.md`; no custom `{"error"}` handler), creates return 201,
  deletes may return 204 with no body or 200 with a body (state which), validation failures are
  400 (FastAPI: 422).
- Never ship: `node_modules`, `package-lock.json`, `.venv`, `__pycache__`, `.pytest_cache`,
  `.ruff_cache` (one reference leaked these; do not copy that), `target`, `bin`/`obj`, `vendor`,
  `Gemfile.lock`, `composer.lock`, `.dart_tool`, `build`, `dist`, `log`, `tmp`, `.bundle`, `.idea`, `*.iml`,
  report XMLs. Exception: Flutter ships
  `pubspec.lock` and `.metadata` (as the reference does).

Question directory: `skeleton/<project>/...`, `solution/<project>/...` (identical trees),
`skeleton.zip` (with `<project>/` at its root, as the setter download is), `problem_statement.md`,
`platform_config.json` (section 6) and `design.json`.

## 3. Tests

- Hidden test names start with the ticket id: `RSV-201: a party that exactly fills the room is
  confirmed` (Node test / Vitest / Flutter / RSpec descriptions), `test_exp201_...` (pytest),
  `lib301...` method names (JUnit), `TestLNK401...` (Go), `Cln501_...` (xunit), `testHlp601...`
  (PHPUnit). Reports then read per ticket.
- The hidden file starts with a comment listing tickets and per-ticket counts, e.g.
  `// Hidden tests. Names start with the issue: RSV-201 (7), RSV-202 (7), RSV-205 (5), RSV-206 (5).`
- Every feature ticket has at least 3 hidden tests; every bug ticket at least 2. A test of behaviour that
  already worked would pass on the skeleton, so assert it in the same test as the case the bug breaks.
- **Every hidden test fails on the skeleton** (SKILL.md gate 5 stands). The references violate this
  in one place, which is the warning: in 41676 a stub returning `'waitlisted'` let 7 of 24 hidden
  tests (zero capacity, oversize party, cancel-unknown 404...) pass on the starter. Give each stub a
  neutral return that matches NO expected answer (or throw), and give each negative-path test a
  positive precondition that needs the candidate's code (SKILL.md stage 6e).
- Sample tests are small smoke tests with their own names (no ticket prefix needed), not a copy of
  hidden tests; at least one per half needs ticket work, and they may also exercise existing
  behaviour (so a sample may pass on the skeleton).
- Each test builds its own fresh app/store (no shared state, no ordering dependence).

## 4. README.md (ships in the project, both trees)

Exact shape (from the references); fill the angle brackets, keep the rest:

````markdown
# <Project Title>

<One sentence: what the app does.>

Your issues (<FIRST-ID> to <LAST-ID>) are in the **question description**.

| Folder | Stack | Port |
|---|---|---|
| `backend/` | <stack line from the stack file> | 8000 |
| `frontend/` | React 19 · TypeScript · Vite · Vitest | 5000 |

The frontend calls the API through `/api`, which Vite forwards to port 8000. Data is kept in
memory (`backend/<store file>`).   <PHP: "Data is kept in a JSON file in the system temp folder">

## API

| Method | Path | Does |
|---|---|---|
| GET | `/api/health` | `{"status": "ok"}` |
| <one row per endpoint: method, path, what it returns, status codes> |

## Running

**Run** in the IDE; **Preview** opens the app. By hand:

```bash
cd backend && <install> && <start>
cd frontend && npm install && npm start
```

## Tests

```bash
cd backend && <sample test command>
cd frontend && npm run test:sample
```
````

Flutter: one `app/` row, no proxy sentence and no API table (the statement also drops **Backend** and
**API Specifications**). The sample test command is the plain runner, without report flags or pipes.
The README never states a ticket's rules (only which issue an endpoint belongs to, e.g.
"Spending summary (EXP-201)") and never names the hidden folder.

## 5. Problem statement (`problem_statement.md`)

Replaces SKILL.md Section 7 for v2. Same headings, same order; markdown that pastes cleanly into
the setter's rich-text editor (bold paragraph labels, nested bullet lists, backticked code).

````markdown
# [<Stack display name>] <Scenario Title> - <Subtitle>

You are provided with an existing <domain> application that <what it does today>. The application
currently supports <existing features>. However, <missing features> are incomplete. Additionally,
<the bug symptoms> have been reported.

Your task is to implement the <N> assigned issues in the specified order. <Dependencies, if any.>

**Technical Specifications**

- **Frontend**
  - Framework: ReactJS 19, TypeScript, Vite
  - Testing Framework: Vitest
  - Port: `5000`
- **Backend**
  - <Language/Framework lines from the stack file>
  - Port: `8000`
  - Data Storage: In-memory storage using `backend/<store file>`

**Business Rules**            <optional: cross-ticket rules such as rounding, money units, time zone>

- <rule>

**API Specifications**

- **GET** `/api/<path>`
  - <what it returns; status codes>
- **POST** `/api/<path>`
  - Request body: `{"field": "value"}`
  - <validation and status codes, exact error bodies such as {"error": "already registered"}>

**Tasks**

1. **<ID> – <Ticket title>**
   - Implement `<function>()` in `backend/<file>` for the `GET /api/...` endpoint.   <feature ticket>
   - <every rule, field, ordering, tie-break, rounding and error the hidden tests pin, one bullet each>
   - For example, <one worked example with concrete numbers>.
2. **<ID> – <Ticket title>**                                                          <bug ticket>
   - <symptom as reported, then the correct behaviour, then the edge cases>
3. **<ID> – <Component title>**
   - Implement the `<Component>` component in `frontend/src/components/<File>.tsx`.
   - <exact texts, labels, roles, aria-labels, formats, disabled states the tests query>

**Setup, Execution and Evaluation Instructions**

- Navigate to `/home/project` and run `make frontend_install` and `make backend_install` to install the dependencies.
- Run `make frontend_start` and `make backend_start` in separate terminals from `/home/project` to start the application.
- Clicking the **Run** button executes your code against the sample test cases without generating a score.
- Clicking the **Submit** button evaluates your code against hidden test cases covering both frontend and backend functionalities. Your final score is based exclusively on these hidden test cases.
````

- The Setup section is copied verbatim (the `make` targets are provided by the platform, not by the
  project: never generate a Makefile). Flutter has no frontend/backend split, so it uses only the
  last two bullets with "covering the app's logic and screens" in place of "both frontend and
  backend functionalities".
- SKILL.md stage 7's two-way cross-check applies: every text, label, aria-label, format, field,
  ordering, rounding rule and error body a hidden test pins appears in the statement, and nothing in
  the statement is untested.
- The statement never names hidden test files or the TODO markers' line numbers.

## 6. `platform_config.json` (what the setter's Configuration step needs)

One entry per side, using the stack file's "Platform config" values:

```json
[
  {"config_type": "BACKEND", "framework": "<Node|FastAPI|SpringBoot|Go|.NET|PHP|Ruby>",
   "environment": "<node@24|python@3.14|java@25|golang@1.27|dotnet@10.0|php@8.6|ruby@4.0>",
   "config": {"base": "<node|python|java|golang|dotnet|php|ruby>",
              "build": {"commands": ["<install>"]},
              "deploy": {"port": 8000, "commands": ["<start>"]},
              "source": "backend",
              "evaluate": {"tests": ["<hidden cmd>"], "sample_tests": ["<sample cmd>"], "xmlpath": "<report>"}}},
  {"config_type": "FRONTEND", "framework": "React", "environment": "node@24",
   "config": {"base": "node", "build": {"commands": ["npm install"]}, "pages": {},
              "deploy": {"port": 5000, "commands": ["npm start"]}, "source": "frontend",
              "evaluate": {"tests": ["npm test"], "sample_tests": ["npm run test:sample"], "xmlpath": "xunittest-report.xml"}}}
]
```

The question-level environment (the setter's Environment step) is the backend's (`flutter@3.50`
for Flutter). `source` is the top-level folder name inside `<project>/`.

## 7. Validation (replaces SKILL.md stage 6 steps a to c for v2)

Run each half with the exact config commands, from the half's folder, on both trees:
a. install (`build` command) clean; b. boot: run the `deploy` command, `GET /api/health` returns
200 (frontend: `npm run build` and `npx tsc --noEmit` pass, and the dev server serves `/` and
proxies `/api/health`; if port 8000 is busy on the validating machine, test the proxy with a scratch
copy of `vite.config.ts` pointing at a spare port, and stop the Vite process itself, not only its
`npx` parent); c. hidden and sample commands each write the report at `xmlpath`, with the
tier's test counts; d. solution: all pass; e. skeleton: every hidden test fails (per-test table in
`design.json`). Runtimes: use the stack file's pinned toolchain; if it is not installed, ship
`unvalidated` with that reason (never downgrade a pin to make it run).
