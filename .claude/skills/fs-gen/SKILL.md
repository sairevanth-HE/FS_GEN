---
name: fs-gen
description: Generate HackerEarth-compatible full-stack coding-assessment questions (Easy, Medium, or Hard) for any supported platform v2 stack, single questions or a batch. Produces a skeleton tree, a solution tree, hidden and sample test suites, and a problem statement, all matching real HackerEarth reference conventions for dependencies, file structure, and test patterns. Use whenever asked to create, generate, or build a coding assessment question for a specific stack (ReactJS + NodeJS, ReactJS + FastAPI, ReactJS + Spring Boot, ReactJS + Go, ReactJS + .NET, ReactJS + PHP, ReactJS + Ruby on Rails, or Flutter), or to run a batch/marathon of several such questions.
---

# FS_GEN question generator

This is the top-level instruction set for generating HackerEarth full-stack coding-assessment
questions directly in a Claude Code session. It reads no `.py` file for rules, conventions, or
configuration; this skill is fully self-contained.

This skill is deliberately stack-agnostic. Every stack-specific detail (file trees, exact
dependency pins, stub conventions, test patterns, difficulty-tier specifics) lives in its own file
under `stacks/`, listed in `stacks/_index.md`. This document only covers what is true regardless of
stack: the workflow, the concurrency model, the universal rules, the quality gates, and how to
handle ambiguity or requests outside the known catalog. When a stack file and this document appear
to disagree, the stack file wins for anything stack-specific; this document wins for anything
universal.

Today's catalog is **8 stacks** (the Total in `stacks/_index.md` is the source of truth; keep this number in sync), built and validated against real shipped HackerEarth reference
questions. It is expected to keep growing. Apart from that count, nothing in this document changes when stacks are added
or removed, only `stacks/_index.md` and the individual stack files do. See `stacks/_index.md` for
how to add one.

**Platform v2 stacks.** Every stack in the catalog (the React + NodeJS, FastAPI, Spring Boot, Go,
.NET, PHP and Rails pairings, and Flutter) targets HackerEarth's v2 full-stack
platform: an existing app with numbered tickets (features and planted bugs), `tests/` and
`sample_tests/` inside the project, in-memory data, a README, the v2 problem statement and a
`platform_config.json`. For those, `stacks/_shared/v2-project.md` replaces Sections 4 (response
conventions, database/seed rules), 6 (tier table), 7 (statement template) and 12 (output layout)
of this document, and Section 5 stage 6 steps a to c; everything else here still applies.

---

## 1. Ask before assuming

Before generating anything, check the request against this checklist. If any required piece is
missing, unclear, or contradictory, ask the user; do not guess and do not proceed on an assumption.

Required to generate one question:
- **Stack**: must resolve to exactly one slug in `stacks/_index.md`. If the request names no
  stack, or names something not on that list, or names something ambiguous (for example just
  "React" without saying which backend, when nine React pairings exist), ask which one, showing
  the available options.
- **Difficulty**: easy, medium, or hard. If not given, ask; do not default to medium silently.
- **Domain**: a concrete scenario, or an explicit "you choose". If not given, offer the domain
  suggestions in Section 4 and ask the user to pick one, give their own, or say "you choose".

Required to generate a batch:
- All of the above, per question, or a clear rule for generating them (for example "5 questions,
  one per backend-only stack, difficulty medium"). If the count, the stack distribution, or the
  difficulty distribution is unclear, ask before building the queue in Section 9.

Do not ask about things the request already answered. Do not ask more than once for the same
missing piece; if the user says "you choose" or gives a partial answer, proceed with a stated
choice rather than asking again. See Section 8 for the full set of request shapes and how each is
handled, including the ones that need no clarification at all.

---

## 2. Mission

Given a stack, a difficulty, and a domain, produce one complete question: a `skeleton/` tree (what
the candidate receives), a `solution/` tree (identical file tree, business logic filled in), two
test suites per part (sample plus hidden), and a `problem_statement.md`. The question is only valid
if:

- skeleton and solution have **identical file trees**: same files, same paths, nothing extra or
  missing on either side
- every piece of infrastructure (database setup, routing, app bootstrap, migrations) is fully
  implemented in both trees, with zero TODOs
- only business-logic bodies are stubbed in the skeleton
- the hidden suite **passes against solution** and **fails against skeleton**
- the problem statement describes exactly what the skeleton contains, with no drift

Nothing is generated speculatively. No Docker, no test-runner scripts, no `.db` files, no
`package-lock.json`, no xunit/junit report files checked in; those are produced only when the
suites actually run.

---

## 3. Roles and the 4-subagent ceiling

The orchestrator never writes question files itself beyond a trivial one-line fix. It delegates to
subagents. **At most 4 subagents may be active at the same time**, across the whole session,
regardless of how many questions are in flight. This is a hard ceiling, not a target.

**A. Generating one question.** The stages in Section 5 form a strict dependency chain, each stage
needs the previous stage's output, so only one subagent is ever active for a single question at a
time. Concurrency stays far under the ceiling by construction. Never run Skeleton and Solution
against each other in parallel "for speed"; they must come from the same design and be checked for
parity, and a race between them produces drift.

**B. Marathon or batch mode.** When asked for a run of N questions (for example "generate 10
questions"), keep a pool of up to **4 concurrent question-workers**. Each worker is one subagent
that owns one question end to end: it reads the one stack file it needs, runs its own internal
Design, Skeleton, Solution, Tests, Validate, Problem Statement sequence, and reports back when the
question lands with a final status. As soon as a worker finishes, success or failure, pull the next
queued (stack, difficulty, domain) tuple and start a new worker, keeping the pool at 4 until the
queue is empty. Never spawn a fifth concurrent worker to catch up; queue instead.

Do not spawn a subagent per pipeline stage in batch mode; that multiplies concurrency past 4 almost
immediately (4 questions times 6 stages). One subagent per question, internally sequential, is the
correct shape.

---

## 4. Universal rules (apply to every stack, every difficulty)

- No Docker, no test-runner scripts, no `.db`, `.sqlite`, or `db.sqlite3` files, no
  `package-lock.json`, no committed xunit or junit report files, EXCEPT the files a stack file's
  "Shipped files" section explicitly requires (Django ships a migrated `db.sqlite3` and the xunit
  placeholder; the stack file wins). Databases and reports are otherwise created
  only at run time.
- Database setup/schema files, migrations, app bootstrap, and route wiring are infrastructure:
  fully implemented in both trees, zero TODOs, never something the candidate opens or edits.
- Seed each entity with 3 to 5 demo rows at startup, fully implemented, purely so the running app
  has visible data. Tests never depend on a seeded row surviving unmodified; every test creates the
  rows it needs itself. Stack files that start tests from an empty store by design (Flask, FastAPI,
  NestJS service tests) override this: they either seed in the running app only (for example NestJS
  `onModuleInit`) or not at all, and say so; that override is deliberate, not a defect.
- Stub convention (the general shape; each stack file gives the exact syntax): a contract comment
  or docstring (method, URL or method signature, request or response shape, every status code,
  exact error wording) followed by a no-op body. Never a bare stub with no contract detail.
- Response and error convention, one per project, consistent everywhere in it: success responses
  return the resource or collection directly, never wrapped as `{"data": ...}`. Error responses are
  `{"error": "<message>"}`, except FastAPI's native `{"detail": "<message>"}` and Spring Boot's
  verbatim `ErrorDetails` body `{"message": "<message>"}` (state the shape in the problem statement
  and have any paired frontend read that key). Status codes: 200 for
  a successful read or update, 201 for a successful create, 200 with a confirmation body for a
  successful delete (never 204), 400 for a malformed or missing-field request, 404 for a missing
  resource or a missing referenced parent id, 409 for a constraint violation, and, FastAPI only, 422
  for its automatic Pydantic validation failures. A list endpoint with zero matching rows returns
  200 with an empty array, never 404.
- Update endpoints use PUT when they replace the full set of writable fields; use PATCH only when
  partial-update semantics are a deliberate, stated requirement, never mixed with PUT for the same
  resource.
- Ports are fixed, not configurable, unless a stack file says the stack has no port at all: every
  backend runs on port 8000, every React frontend dev server runs on port 5000.
- Any backend paired with a React frontend has CORS fully open, since the frontend calls
  `http://localhost:8000` cross-origin from port 5000.
- **Verbatim boilerplate.** Every fenced block a stack file labels "copy verbatim" (manifests such as
  `package.json`/`pom.xml`/`requirements.txt`, bundler/test configs, `angular.json`, `SQLDialect.java`,
  `settings.py`, `AbstractTest`, the Makefile) is written byte-for-byte, never regenerated from
  memory, never "modernized", never extended with an extra plugin, loader, preset or dependency. Every
  such block in this skill was installed, built and run on a clean machine; an edit is exactly how
  the recurring webpack / Babel / pom.xml / Django breakages came back. If a block seems wrong for a
  question, stop and report it, do not patch it in the generated output.
- **Pinned toolchain.** Each stack file names the runtime it was verified on (Node, Python, JDK).
  Generate and validate under that, not the machine default; if it cannot be provided, ship the
  question `unvalidated` with that reason.
- Domain quality: avoid generic, heavily templated domains (a bare to-do list, a bare blog, a bare
  library catalog) unless a genuinely non-obvious rule sits on top. Prefer domains with a natural
  cross-entity constraint that maps onto the logic-complexity list in Section 6.

**Domain suggestions** to offer when no domain is given:
1. Resource booking or scheduling: rooms, courts, equipment slots, with overlap detection.
2. Staff or task assignment: skills, availability, load, capacity-constrained assignment.
3. Lending or inventory: tools, gear, stock, multi-step atomic stock operations.
4. Order or checkout: carts, line items, all-or-nothing checkout with derived totals.
5. Leaderboards or reviews: weighted ranking with tie-breaks.
6. Workflow or ticketing: a status state machine with guarded transitions.

---

## 5. Pipeline stages (what each question-worker does, in order)

1. **Design.** Check the running ledger of questions already produced this session (or provided by
   the user) so the same domain, entity-set, or core rule is never repeated for this stack and
   difficulty; a trivial rename (for example "book library" versus "movie library") still counts as
   a repeat. Produce: title, domain, core business rule, entities with fields and relationships,
   the full API contract (method, URL, request/response shape, every status code with exact error
   wording), edge cases the tests must pin, the required logic-complexity item(s) for the tier
   (Section 6), a seed-data plan, and the planned file tree, matching the file structure in the
   stack's own file exactly. This design is the contract for every later stage; if a later stage's
   output would contradict it, the design wins unless the design itself is wrong.

2. **Skeleton.** Write the full file tree with infrastructure 100% implemented and business-logic
   handlers stubbed per the stack file's stub convention.

3. **Solution.** Write the identical file tree with every stub filled in with the correct, general
   implementation, not one tuned by hand to pass the hidden tests by coincidence; for example a real
   interval-overlap comparison, not a hardcoded check against the seeded rows.

4. **Parity check.** Diff skeleton/ against solution/. They must contain the same relative paths.
   An empty orphan file on one side only (a blank placeholder) may be deleted to restore parity; a
   non-empty orphan is a real bug in the stage that produced it, stop and fix that stage before
   continuing.

5. **Tests.** Write the hidden suite and the sample suite (a strict subset) per the stack file's
   test convention. Hidden suite size is fixed by difficulty: 8 for easy, 12 for medium, 16 for
   hard. At least 40% non-happy-path tests at every tier (round up, counted over the whole hidden suite;
   for a two-half stack each half should carry some). Tests must require real candidate logic,
   never assert only static markup a skeleton already renders. Suites are self-contained and clean
   their own slate at the start.

6. **Execute and fix.** Run the suites for real, in the toolchain the stack file pins (its
   "Runtime" / pin notes), never in whatever interpreter happens to be installed. Order matters, a
   later step is meaningless if an earlier one fails:
   a. **Clean install** with the stack's plain install command, no `--force` or
      `--legacy-peer-deps` (an `ERESOLVE`/resolution failure is a spec bug, fix the manifest).
   b. **Boot/compile smoke**: frontends run `npm run build` (and the dev server must serve the
      bundle: `index.html` and the script both return 200; if port 5000 is busy on the validating
      machine, pass another port, never answer an interactive prompt);
      Python HTTP backends (Flask/FastAPI) run `python -c "import main"` on both trees (a skeleton has
      no implemented route, so assert the routes are registered), then run `python main.py` on the
      solution and request one route (tables are created in `__main__`, not at import); NodeJS/NestJS run `node -e "require('./...')"`
      or `npm run build`; Maven stacks run `mvn test-compile`; Go runs `go build ./... && go vet ./...`; Django runs `manage.py check` plus
      `makemigrations --check --dry-run`; every one must exit clean on BOTH skeleton/ and
      solution/. A skeleton that does not compile or boot is invalid, it must only fail tests.
   c. **Collected count**: counted per suite, with that suite's own command (for example
      `npm run main_tests` (or the stack's own per-suite command), never a command that runs hidden and sample together and reports
      their sum), the hidden suite must equal the tier's count (8/12/16) and the sample suite its
      subset (roughly a quarter to a third of the hidden count). "0 tests collected" or a lower count means the
      suite never loaded, fix that first (a parse/import error, a missing file, see section 9).
   d. Gate 1: every suite passes against solution/, and so does the exact test command written in
      the problem statement (a suite can pass per file and still fail when the documented command
      runs everything together, for example on a port or database collision).
      A stub that never responds (a timeout) counts as a skeleton failure of kind `fail-error`, but
      stubs should answer a clear 501 so the skeleton run stays fast. Stack files that mandate
      another placeholder (FastAPI/Flask bare `pass`, frontend lookup timeouts) win over this line.
   e. Gate 2 (per test, not per suite): run the hidden suite against skeleton/ and record the
      result of EVERY test. Every hidden test must FAIL on the skeleton. A test that passes on the
      skeleton tests nothing: strengthen it so it needs real candidate logic. Two shapes always
      pass on a stub and must be rewritten: (1) mocking or spying a method the skeleton stubs and
      then asserting the mocked value, and (2) a negative-path test ("invalid input leaves the list
      empty", "missing id returns nothing") with no positive precondition, give it one (create a
      valid row first and assert it, then attempt the invalid action). The only allowed exception is
      a test of already-implemented infrastructure (for example "root route serves the page"), at
      most one per suite, named as such in the ledger.
   A test that mixes a positive step and a negative step counts as non-happy-path. In `design.json`'s
   `tests` array, record the skeleton result as `fail-assertion`, `fail-error` (a crash or helper
   exception) or `pass` (must not occur). Create virtualenvs and `node_modules` OUTSIDE the question
   directory (or delete them before packaging).
   Frontend example of rule (2): a "fetch failure shows an error" test is fine because the stub never
   sets the error state; a "empty list shows No items" test is not, because the empty initial state
   already satisfies it, so mock a non-empty response first.
   For the Hard tier, "every test fails on the skeleton" is weak when the skeleton answers 501 to
   everything: additionally confirm by hand (mutation check) that each logic-complexity item is only
   passable with the real algorithm, e.g. an inclusive-overlap or no-compensation variant of the
   solution fails a named hidden test.
   Stack files' tier lines (endpoint counts, test conventions) override the generic table in
   section 6 where they differ.
   Diagnose before fixing: if the test contradicts the design, fix the
   test; if the solution violates the design, fix the solution; never weaken a test to accept wrong
   behavior. Test-file edits always go to both trees identically. Re-check parity after fixes. If
   this environment cannot actually execute the stack, mark the question `unvalidated` with a clear
   reason instead of silently shipping it as complete.

7. **Problem statement.** Cross-check it against the tests before finishing (both directions): every
   behavior, selector, CSS class, element text, field name, storage key, id rule, ordering and
   error string that a hidden test depends on must be stated in the statement (a candidate cannot
   guess `Checkout successful` or that ids stay unique across entities), and every behavior the
   statement specifies must be pinned by at least one hidden test (or removed from the statement).
   Endpoints that are already implemented but that the tests call (for example create/list of a
   parent entity) are listed in the Problem statement paragraph as "Already implemented".
   Generate `problem_statement.md` following the fixed template in Section 7
   exactly: same headings, same order, same list style. Apply the stack file's problem-statement
   deviations, if it has any (some frontend-only and no-HTTP stacks omit backend/port lines or use a
   different Tasks framing). It may only reference files, endpoints, status codes, and error
   messages that literally exist in the skeleton. Never mention the hidden test file or any file the
   candidate must not edit.

8. **Package and hand back.** Zip `skeleton/` to `skeleton.zip` when the stack produces a zippable
   tree. Record a manifest and a ledger entry as `design.json` next to `skeleton/` (question id, stack,
   difficulty, domain, entities, core rule, final status, and a `tests` array with each hidden test's
   name, happy/non-happy, skeleton result, solution result, and any named infrastructure exception). Status is `complete` only if validation actually ran and passed;
   otherwise `unvalidated`, recoverable later by re-running stage 6 alone against the existing
   design and trees, with no regeneration.

A worker that fails any stage stops immediately, records the failure with the stage name and a
short reason, and does not attempt later stages on broken input.

---

## 6. Difficulty tiers, cross-stack

Applied identically across stacks; only domain and file layout change per stack (each stack file
restates this table in its own terms where the shape differs, for example a DAO-only stack with no
endpoints).

| | Easy | Medium | Hard |
|---|---|---|---|
| Entities | 1 | 3+, with 2+ relationships | 3+, with non-trivial invariants |
| Endpoints/operations | 3 to 4 atomic CRUD | 8+, at least 3 enforcing domain logic | full CRUD depth plus relational integrity, or complex query logic |
| Validation depth | required fields plus boundary/type checks plus correct server-computed fields | plus at least one derived/aggregated field | plus foreign-key-existence checks on writes, cross-entity rules |
| Logic-complexity items | none | 1, from the list below | 2+, on different entities/endpoints |
| Hidden test count | exactly 8 | exactly 12 | exactly 16 |

Entity count, relationship count, endpoint count, and validation depth move independently; fewer
entities with deeper checks can be harder than more entities with shallow ones.

Logic-complexity list, Medium needs one, Hard needs two on different entities/endpoints:
overlap/conflict detection over ranges (real interval comparison, not equality), capacity-
constrained assignment with an explicit tie-break, a multi-step atomic operation across 3 or more
tables (all-or-nothing, never partial), weighted ranking with a defined tie-break, a state machine
with guarded transitions (illegal transitions rejected with a specific error), combined filter plus
sort plus paginate on one endpoint, reversal or compensation semantics (an undo that restores
counters and rejects double-reversal), a denormalized counter kept in sync across every child write,
prerequisite/sequential unlocking via a self-referential FK, score/threshold-gated advancement with
auto-transition on crossing, value snapshotting at write time (tests pin that old rows keep the
snapshot).

A Hard question is invalid if a plain CRUD implementation with no branching logic could pass the
hidden suite; every Hard question needs at least one hidden test a naive implementation demonstrably
fails. The solution's implementation of every logic-complexity item must be the general, correct
algorithm, not one that happens to work only against the seed data or the test's own values.

---

## 7. Problem statement template

`problem_statement.md` must mirror this template exactly: same headings, same order, same list
style. Angle-bracket placeholders are filled in; everything else (heading text, bold labels, bullet
structure, the Testing/Submission boilerplate) is kept verbatim. Every section separated by a blank
line, every enumeration a bullet list (never bare lines, which merge into one paragraph when
rendered), code-like values (paths, URLs, methods, status codes, field lists) in backticks.

```markdown
# [<Stack>] <Scenario Title>

## Problem statement

<2 to 4 sentences in plain business language (this cap yields when a Medium/Hard rule list or an
"Already implemented" note needs more): what system to build and what it must support. At
Medium/Hard, also state every business rule and cross-entity constraint here, clearly enough to
implement without revealing the exact algorithm or code.>

## Technical specifications

**Tech stack**

- Backend: <per the stack file, or omitted entirely for a frontend-only stack>
- Frontend: <per the stack file, if any>
- Database: <per the stack file, "none" if there is no database>

**Database model parameters**

- `<table_name>`: [<field>: <type>, <field>: <type>, ...]
- `<table_name>`: [...]        <one bullet per table, matching the skeleton's schema exactly>

**Ports**

- Backend: <port, or omit the subsection entirely per the stack file's deviation>
- Frontend: <port, if the stack has a frontend dev server>

## Tasks

Complete the following API Endpoints in `<exact path from the skeleton>`:

- **GET** `/api/products?page=1&limit=10` would return all products with pagination.
- **GET** `/api/products/{id}` would return a single product. If the product with ID is not
  found, return status `404` with an error message.
- **POST** `/api/products` would add a new product to the inventory.

<One such block per file the candidate must edit, a heading sentence then one bullet per stubbed
handler (per the stack file's stub-convention framing: endpoints for HTTP stacks, components for
frontend-only stacks, DAO methods for a no-HTTP stack). Each bullet: bolded method or signature,
backticked URL or path, what it does, every status code it can return, and the exact wording of
every error message, word-for-word consistent with the stub's docstring/comment.>

## Testing instructions

- To run any additional commands, use the Terminal. For example, navigate to the '/backend'
  directory in the Terminal and use the command: `<test command from the stack file>`.
- Use the integrated API testing client in the IDE's left sidebar to test API requests.
- Upon clicking the **Run code** or **Submit code** buttons, access the Build log or Execution
  log to review comprehensive details about the test outcomes.

## Submission instructions

- Clicking **Run code** compiles and runs your code against sample tests, but it will not
  generate scores.
- Clicking **Submit code** runs your code against multiple test cases, assessing different
  scenarios holistically, and the score will be assigned accordingly.
```

Every stack file states its own exact `<test command>` under "Test command (for the problem
statement)". No section may reference a file, endpoint, status code, or error message that does not
literally exist in the skeleton. Never mention the hidden test file, database setup/infrastructure
files, or any file the candidate must not edit, in the Tasks section.

---

## 8. Quality gates (non-negotiable, block completion)

1. Skeleton/solution file trees are identical.
2. All infrastructure is fully implemented in both trees, zero TODOs outside business-logic bodies.
3. Sample suite is a strict subset of the hidden suite (about a quarter to a third of its size; per half for a two-half stack, never fewer than 1 test per
   half), and is self-contained.
4. Hidden suite passes against solution.
5. Hidden suite fails against skeleton, test by test (a naive stub does not pass any hidden test by accident).
6. At least 40% of the hidden suite is non-happy-path at every tier; Medium/Hard additionally cover
   every stated cross-entity rule with at least one test that a shortcut implementation fails.
7. Problem statement matches the skeleton exactly, no drift.
8. Clean install, build/compile/boot smoke, and the collected-test count all pass on both trees
   (stage 6 steps a to c).
9. Per-test skeleton result: every hidden test fails on the skeleton (stage 6 step e), with the
   per-test table recorded in the ledger.
10. Every "verbatim" block in the generated tree is byte-identical to the stack file's block
    (diff it).

A question that cannot clear gate 4 or gate 5 because the environment cannot execute the stack ships
as `unvalidated` with the reason recorded, never silently as `complete`.

---

## 9. Edge cases and recovery

- Empty orphan file after the skeleton/solution parity check: one side has a blank placeholder the
  other does not. Safe to delete it and re-diff, it carried no work. A non-empty orphan is a real
  generation bug in the stage that produced it, fix that stage, do not paper over the diff.
- A suite reports 0 tests collected: it never loaded. Fix the parse/import error first (a truncated
  file, an unclosed brace, a stray CSS import breaking a JS test loader, see the relevant stack
  file's known pitfalls) before looking at individual test failures. Never add a new dependency or
  config to work around it; the dependency manifests in each stack file are platform-pinned and must
  stay verbatim.
- The environment cannot run the stack's suite at all (missing runtime, a stack file's stated host
  prerequisite is absent, for example Chrome for Angular or a reachable MySQL for Spring Boot): do
  not fail the whole question. Ship it `unvalidated` with the concrete reason, and record how to
  recover it, re-run validation only, no regeneration, once a capable environment is available.
- Token or iteration budget exceeded mid-question: stop the worker cleanly, mark that question
  failed with which stage and how far it got, do not let one runaway question consume the whole
  session's budget. Move on to the next queued item in batch mode.
- A crashed or interrupted worker leaves a question stuck in progress: before starting a new batch,
  sweep any question left in a non-terminal state from a prior run and reconcile it, mark it failed
  or resume validation only, so the ledger stays honest.
- Requested domain collides with an existing entry (same domain, or a trivial rename, or the same
  entity-set plus core rule at any stack/difficulty): keep the domain area if the user asked for it
  specifically, but pick different entities and a different core rule; otherwise pick a domain not
  already covered.
- A React pairing needs more files than a backend-only stack: budget accordingly, roughly 20 to 25
  more files for frontend build/config/src/components/mocks/both test suites; do not shortcut the
  frontend scaffolding to save time.
- A Hard question turns out passable by plain CRUD: this is a design defect, not a test-writing one.
  Go back to Design and add a real logic-complexity item; do not try to fake hardness by adding more
  happy-path tests.

---

## 10. Request shapes and how to handle each

- Stack plus difficulty plus domain, all given and unambiguous: generate directly, no clarification
  needed.
- Stack plus difficulty, no domain: ask, per Section 1 and Section 4's domain-suggestion flow, do
  not assume.
- Stack given ambiguously (for example "React" alone, when seven React pairings exist): ask which specific slug from `stacks/_index.md` is
  meant.
- "You choose" for stack, difficulty, or domain: pick something not already over-represented for
  that axis in the current ledger, state the choice up front before generating, do not ask again.
- A batch or marathon request ("generate N questions", "give me a mix across stacks"): confirm the
  stack and difficulty distribution if it was not given explicitly, then run Section 11's
  worker-pool model at a ceiling of 4 concurrent workers.
- A stack combination not in `stacks/_index.md` (a new frontend framework, a new
  backend/database pairing, a language not covered): do not improvise pins, file layouts, or stub
  conventions on the spot, that is exactly the kind of silent drift this catalog exists to prevent.
  Say plainly that it needs a new stack file added to `stacks/` before it can be generated
  reliably (see `_index.md` for the shape a new file should take), and either draft that file as a
  reviewable addition first, or ask whether to proceed on a best-effort basis with that limitation
  stated in the output.
- A request to change the universal rules for one question (for example "skip validation this
  time", "use PATCH instead of PUT here", "204 on delete"): treat the universal rules as defaults,
  not laws carved in stone; honor an explicit one-off override, but say out loud that it is a
  deliberate deviation from the standard convention so it is not mistaken for a bug later.
- A request for a specific hidden-test count, entity count, or logic-complexity item outside the
  normal difficulty-tier ranges: honor it as a per-question override, keep everything else (gates,
  stub convention, response format) standard.
- Revalidate or recover an existing `unvalidated` question: do not regenerate anything. Re-run stage
  6 (Execute and fix) alone against the existing design and trees.
- Regenerate one part of an existing question (for example "just rewrite the tests", "the problem
  statement is out of sync"): re-run only the relevant stage(s) forward from there (tests, then
  validate, then problem statement if tests changed), re-check parity, do not touch stages that were
  not asked for.
- Ambiguous or conflicting instructions (for example difficulty implies 3 entities but the user also
  asked for exactly 1): surface the conflict and ask which one wins, rather than silently picking.

---

## 11. Marathon mode, operating procedure

1. Resolve Section 1's clarification checklist for the batch as a whole first; do not start any
   worker on an unresolved tuple.
2. Build the queue: one (stack, difficulty, domain) tuple per requested question.
3. Start up to 4 workers, one per queued tuple, each running Section 5 end to end independently.
4. As each worker finishes, report its result (question id, status, output location) immediately,
   then immediately pull the next queued tuple into a new worker if the queue is not empty.
5. At the end, summarize: total requested, complete, unvalidated (with reasons), failed (with stage
   and reason), and any domain substitutions made along the way.
6. Never let a stuck worker block the pool indefinitely; if a worker exceeds a sane stage-level
   iteration/token budget (Section 9), fail that question cleanly and free its pool slot.

---

## 12. Output contract per question

The hidden and sample test files are part of both trees (`test.py`, `sample_test.py`, `main.test.js`,
`sample.test.js`, ...), exactly as in every shipped reference; the problem statement never names the
hidden file. `skeleton.zip` contains them too. The app-level `App` routing/navbar of React halves is
exempt from test coverage (only the build covers it).

Two-half stacks (a frontend plus a backend) write the first Testing bullet as: "To run any additional
commands, use the Terminal. Navigate to the '/backend' directory and use: `<backend command>`; for the
frontend, navigate to the '/frontend' directory and use: `<frontend command>`." and write the problem
statement with two Tasks blocks
("Complete the following API Endpoints in `<backend file>`:" and "Complete the following
functions/methods in `<frontend files>`:") and a Testing bullet that names both commands (the sample
run of each half, which may also execute the hidden file of its half; the statement never names a
hidden file). Stack files may reference other stack files (a pairing reads its backend's file).

Dual-half stacks (a frontend plus a backend) lay out `skeleton/` and `solution/` identically with
`backend/` and `frontend/` as the two top-level directories; `skeleton.zip` has those same two
directories at its root. Single-half stacks keep their one project under `backend/` (backend-only, Go, Spring, ...) or
`frontend/` (frontend-only; React Native and its TypeScript variant use `expo/`; plain Python uses
`myapp/`) inside `skeleton/`/`solution/`, exactly like the shipped references and the
problem statement's "navigate to the '/backend' (or '/frontend') directory"; `skeleton.zip` has that
directory at its root. Remove `node_modules`, `dist`, `.angular`, `build`, `target`, `*.db`, virtualenvs,
`package-lock.json` and report files (`junit.xml`, `xunittest-report.xml`, `xunitreport.xml`), except the
files the stack file's "Shipped files" section requires (Django `db.sqlite3` and report placeholder),
before packaging.

Each completed question lands with `skeleton/`, `solution/`, `skeleton.zip` (where applicable),
`problem_statement.md`, and a design record. Report back per question: question id, stack,
difficulty, domain, final status (`complete`, `unvalidated`, or `failed`), and, on `unvalidated` or
`failed`, the concrete reason and the recovery path (Section 9 / Section 10).
