# FS_GEN skill changelog

Tracks changes to `.claude/skills/fs-gen/` (`SKILL.md` + `stacks/*.md`) only — the interactive
Claude Code skill. It does not track the separate Python pipeline (`pipeline.py`, `agents/`,
`core/`, `services/`), which has its own code history and has intentionally diverged from this
skill (see team decision: skill-only maintenance going forward).

This file has no prior git history to reconstruct from (the skill directory was never committed
before this log started), so entries begin at the first version captured in-session.

## v1 — baseline (pre-existing)

19 stacks: `flask-sqlite3`, `nodejs-sqlite3`, `fastapi-sqlite3`, `django-sqlite3`, `nestjs`, `go`,
the 4 React-plus-backend pairings, `reactts`, `angular`, `react-native`, `react-native-ts`, `vuejs`,
`nextjs`, `springboot`, `spring`, `python-plain`. Universal rules, quality gates, difficulty tiers,
and the problem-statement template as documented in `SKILL.md`.

## v2 — team QA bug-fix round

Triggered by team testing feedback: webpack issues on every React-pairing stack, no UI rendering on
ReactTS/Angular/NextJS, and a missing plain-JS React option.

- **`stacks/_shared/react-frontend.md`** — `webpack.config.js`'s `output.publicPath` and the
  `DefinePlugin` `REACT_APP_HASH` substitution now fall back to `'/'` / `''` when the env var is
  unset. Previously resolved to the literal path `/undefined/` outside HE-IDE, serving a blank page
  on every React-pairing stack's local dev server. Fixes the "webpack issue" feedback.
- **`stacks/angular.md`** — added an explicit `src/index.html` template with `<base href="./" />`.
  Previously listed in the file tree but never specified; the generator improvised and dropped the
  base tag, breaking Angular's router/asset resolution (blank page). Fixes "Angular — no UI
  rendering."
- **`stacks/nextjs.md`** — `getServerSideProps`'s stub now always ends with a guaranteed
  `return { props: { items: [], url: BASE_URL } }`, even before the candidate fills in the fetch
  logic. Previously the stub could fall through with no return at all, which crashes Next.js's "did
  not return an object" check before any UI renders. Fixes "NextJS — No UI."
- **`stacks/reactjs.md`** (new) — added a plain-JavaScript React frontend-only stack (slug
  `reactjs`), modeled on `reactts.md` minus TypeScript, reusing `_shared/react-frontend.md`.
  Registered in `_index.md`. Closes the "No reactJS framework" catalog gap (previously only the
  TypeScript variant, `reactts`, existed).
- **`stacks/_index.md`**, **`SKILL.md`** — stack count bumped 19 → 20 to include `reactjs`.

Reported but not fixed in the skill (environment/scope, not a skill-doc bug):
- Go + MySQL: `go.md` already documents "ship unvalidated if no reachable MySQL" — an environment
  prerequisite for whoever is testing, not a spec defect.
- VueJS first-try package errors: not reproducible from static inspection, no generated artifact
  existed to diagnose; needs a live rerun with logs if it recurs.

## v3 — difficulty-tier differentiation tightening

Triggered by repeated team feedback: "Easy, Medium, Hard generation is the same with minimum
difference in structure, coding style, testcases." Investigation found the real gap was inconsistent
Hard-tier wording across stack files — several described only extra validation/architecture depth
(more FK checks, stricter status codes, one more stubbed layer) with no requirement for a genuinely
different algorithm, while others already required two distinct logic-complexity items. That
inconsistency is exactly the shape of "Hard reads like Medium with more of the same."

- **`stacks/fastapi-sqlite3.md`**, **`django-sqlite3.md`**, **`flask-sqlite3.md`**,
  **`nodejs-sqlite3.md`** — Hard tier now explicitly requires 2 distinct Section-6
  logic-complexity items (not just deeper validation/serialization), with the "a plain CRUD
  implementation must fail the hidden suite" invalidity check stated inline.
- **`stacks/go.md`** — Hard tier now requires 2 distinct logic-complexity items implemented in the
  service layer, not just one more stubbed architecture layer (stubbing the controller was
  previously the only Hard-specific requirement, which is structural depth, not logic depth).
- **`stacks/springboot.md`**, **`stacks/nestjs.md`** — already referenced Section 6, but said "a" /
  "at least one" logic-complexity item; bumped to the correct "2 distinct" items per Section 6's
  Hard-tier requirement.
- **`stacks/reactts.md`**, **`stacks/angular.md`**, **`stacks/reactjs.md`** — Hard tier previously
  said "item X and/or item Y" (satisfiable by just one); changed to require both, explicitly stating
  "a naive or partial implementation of either item in isolation must fail hidden tests that target
  the other," matching the stronger pattern already used in `react-native.md`/`nextjs.md`.

Left unchanged (already concrete and correctly adapted for their shape): `spring.md` (DAO-only,
no HTTP layer), `python-plain.md` (algorithm/debugging archetype), `vuejs.md`.

## v4 — second QA round: every fix reproduced and verified by a real build

Triggered by the second team review reporting the same classes again (webpack on React stacks,
Babel on React+TS, pom.xml plugin error on Spring/Spring Boot, Django boilerplate compile error,
Angular tests passing without a solution). v2 fixed symptoms by reading specs; this round
reproduced each failure on a clean machine (Node 22, JDK 21, Maven 3.8, Python 3.9/3.12) by
building a project from the skill's own fenced blocks, fixed the root cause, and re-ran the same
build to confirm. Reference files: the shipped questions in `~/Downloads/Download/Downloads/`.

- **`stacks/_shared/react-frontend.md`** — `@babel/polyfill` was required by webpack's `entry` but
  missing from `package.json`, so every React stack failed with "Module not found: Can't resolve
  '@babel/polyfill'" (v2 only fixed `publicPath`, never this). Added it to `dependencies` (matches all
  shipped references). Semantic UI CSS now loads from a CDN `<link>` in `index.html` like the
  references, instead of a `semantic-ui-css` import that has no dependency behind it. `exclude` is
  now the regex `/node_modules/` (the string form never matched, so Babel compiled `node_modules`).
- **`stacks/reactts.md`** — `package.json` was prose ("shared block plus extras") and the result
  failed `npm install` with `ERESOLVE` (Testing Library 12 vs React 18). Now a full verbatim,
  fully pinned `package.json`, `webpack.config.js` and `jest.config.js`. All Babel removed from this
  stack (no `.babelrc`, no `babel-loader`, no `@babel/*`): `ts-loader`/`ts-jest` cover everything, and
  a `.babelrc` naming uninstalled presets was the "Babel configuration issue". `webpack` pinned to
  `4.47.0`: `4.43.0` crashes on Node 17+ with `ERR_OSSL_EVP_UNSUPPORTED`. React 18 mount API
  (`createRoot`) and router v6 documented.
- **`stacks/springboot.md`** — `pom.xml` was a fragment; now the whole file verbatim (adds
  `modelVersion`, coordinates, `spring-boot-maven-plugin` with no config, the `<reporting>` block),
  with a ban on hand-written `<build>` plugins. Embedded the real `SQLDialect.java` (the spec said
  "copy verbatim" but never supplied it), `application-test.properties`, the `Makefile`, and the full
  `AbstractTest.java`. `GenerationType.IDENTITY` replaced by `AUTO` (IDENTITY fails at boot with this
  dialect). Removed the `mvnw` instruction (no wrapper jar can be written by hand).
- **`stacks/spring.md`** — same: two complete verbatim `pom.xml` variants (SQLite default,
  bean-wiring only) with `maven-compiler-plugin 3.8.1` and `maven-surefire-plugin 2.22.2` pinned,
  full SQLite `applicationContext.xml`, JUnit 4 only (a Jupiter test is silently 0 tests under
  Maven 3.8's default surefire). MySQL variant documented as needing a reachable server.
- **`stacks/django-sqlite3.md`**, **`stacks/reactjs-django-sqlite3.md`** — the stack never named an
  interpreter; on Python 3.12 Easy dies at import (`unittest-xml-reporting`) and Medium/Hard dies at
  import (`django-nose` needs `imp`). Added a "Runtime" section (Easy 3.8, Medium/Hard 3.9), a full
  `settings.py` block, `base.html` in the file tree (the stub placeholder renders it), a rule to
  generate migrations instead of hand-writing them, and a collected-test-count gate (a generated
  question had `tests/` with no `test.py`: "Ran 0 tests ... OK").
- **`stacks/angular.md`** — the component test pattern used Jasmine `spyOn(...).and.returnValue`
  (does not exist under Jest 29) and, worse, mocked the very method the skeleton stubs, so it passed
  with no solution (exactly the team's "few tests pass without the solution"). Pattern rewritten to
  drive the real service; documented that negative-path tests need a positive precondition. Embedded
  the byte-identical `angular.json`, `tsconfig.app.json` and `main.ts` from the references.
- **`SKILL.md`** — stage 6 now runs clean install, build/compile/boot smoke and a collected-count
  check before the gates, and gate 2 is per test (every hidden test must fail on the skeleton).
  New universal rules: verbatim boilerplate (diff it, never regenerate or extend) and pinned
  toolchain. Gates 8 to 10 added.
- **`stacks/*.md`, `_index.md`** — removed stale references to a non-existent `MASTER_PROMPT.md`
  (now `SKILL.md`) and a stray `=` in the `_index.md` title.

Not changed (out of scope this round, to be verified the same way before the next release): the
Flask, FastAPI, NodeJS, NestJS, Go, VueJS, NextJS and React Native specs were not rebuilt from their
blocks; the same classes of bug (unlisted dependency, un-pinned runtime, weak skeleton tests) may
exist there.

## v5 — three new pairings, tested by real end-to-end generation

New stacks (catalog 20 -> 23): `reactjs-springboot`, `angular-springboot`, `angular-django-sqlite3`,
plus the shared `_shared/angular-backend.md` (Angular frontend over a real backend: `HttpClient`
service as the stub location, `HttpTestingController` tests that fail on the skeleton, a
`backend-url.ts` that works both on HE-IDE and on localhost). Verified in isolation first
(HttpTestingController skeleton-fails/solution-passes; Spring CORS bean answers a real preflight),
then by four parallel full generations that followed the skill literally (reactjs-springboot easy,
angular-springboot easy, angular-django easy, reactts medium): clean install, build, collected
counts, and every hidden test failing on the skeleton and passing on the solution.

Defects those generations surfaced, fixed:
- `reactts.md`: contradictory `Constants.ts` default; typed-return stubs did not compile (TS2355), so
  stubbed helpers are `Promise<void>` state setters; where client-side logic lives at Medium/Hard;
  `src/types.ts`; fixed `index.html`/`.gitignore`; problem-statement `/frontend`; per-suite count.
- `angular.md`: wrong relative import in the test pattern; added verbatim `tsconfig.spec.json` and the
  small fixed files; heading fixed.
- `angular-django-sqlite3.md`: dedicated `requirements.txt` and `settings.py` deltas (the generic block
  put `tests`/`sample_tests` at top level), one CORS spelling, per-test seed wipe.
- `_shared/angular-backend.md`: Easy tier has the service too; sample split; two-command Testing text.
- `springboot.md`: Java-8-only API warning, Hibernate naming, error body is `{"message"}`, `index()`
  in its own class, helper duplication, one test convention for Easy.
- `_shared/react-frontend.md`: runtime (Node 16 to 22, never webpack exactly 4.43), literal
  `.gitignore`/`.eslintrc`, render components not `App` in tests, create-view assertion without a list.
- `SKILL.md`: counts are per suite and sample size guidance; dev-server port collision; dual-half
  output layout and zip root; Spring error-body exception; non-happy-path rounding; frontend example
  of the stub-passing test shapes; stack tier lines override the generic table.

## v6 — Go, Django and Angular review items closed

Covers the remaining items of the team's second review. Each reproduced first, then re-verified;
then Go Medium/Hard, Django Medium and Angular Medium were generated end to end with an independent
audit (problem statement vs skeleton, test quality). All passed: every hidden test fails on the
skeleton and passes on the solution.

- **`stacks/go.md`** — "compilation issues": the skill never supplied `go.sum` (build failed with
  `missing go.sum entry`), `run.sh` or `.golangci.yml`; the Hard `main.go` called `SetupRoutes(router)`
  while the Hard routes/tests use `SetupRoutes(router, config.DB)`. Embedded all verbatim (Easy/Medium
  and Hard `go.mod`/`go.sum`), added the Hard `main.go` variant, Go toolchain and MySQL-in-Docker
  validation recipe, lint-clean doc comments on `db.go`/`main.go` (the blocks failed `revive`, making
  `run.sh` exit 1). "Test cases UI missing": a stub returning `nil, nil` plus a test dereferencing it
  panics the whole test binary, so `xunitreport.xml` listed 1 to 2 tests instead of all (a shipped
  reference shows the same); tests now nil-guard with `t.Fatalf`, and validation requires `tests`
  equals the tier count with no `panic:`. Also: JSON error helper and `AppError` status mapping
  (SKILL.md requires `{"error": ...}`), `mux.Vars` ids instead of the reference's unusable `?id=`
  quirk, seeding location, per-test table reset, `TestSample*` naming and command, Hard stub examples.
- **`stacks/django-sqlite3.md`** — written to make Django test cases trustworthy: migration order
  (generate 0001 before hand-writing 0002_seed), `ModelForm` unique validation turning 409 into 400,
  `transaction.atomic()` under `TestCase`, JSON serialization of Decimal/date, 501 JSON placeholder
  (a 200 `{}` placeholder coincided with expected responses), `utils.py` for shared helpers.
- **`stacks/angular.md`, `SKILL.md`** — problem statement vs skeleton: the statement must now list every
  selector, class, element text, form field, route and storage key the hidden tests read, and every
  specified behavior must be pinned by a test (stage 7 cross-check); frontend-only problem-statement
  deviations spelled out; stub placeholder idiom; Node 22 verified; expected bundle-budget warning;
  `frontend/`/`backend/` project directory rule and pre-package cleanup; Go smoke step; Hard-tier
  mutation check; non-happy classification for mixed tests; `design.json` result vocabulary.

## v7 — older stacks rebuilt by generation (round 1 of 2)

Each stack below was generated end to end by following the skill, validated for real (clean install,
build/boot smoke, per-suite counts, every hidden test failing on the skeleton and passing on the
solution, mutation checks, statement-vs-skeleton audit), and its defects fixed. All passed except
VueJS, which found a real build defect.

- **VueJS (defect, fixed):** a clean `npm install` then `npm run build` failed on both trees:
  `vue-router ^4.0.0-0` floated to 4.6.4, whose `?.` syntax vue-cli 4.5's webpack 4 cannot parse
  (the "VueJS first-try package errors" from round one). Pinned the versions the shipped references
  resolved to (vue 3.2.36, vue-router 4.0.15, vuex 4.0.2, test-utils 2.0.0, vue-jest 5.0.0-alpha.10),
  added the unspecified small files as verbatim blocks (`.env` `VUE_APP_HASH=dist`, eslintrc with
  `no-unused-vars` args none so stub parameters do not fail the build, public/index.html, tailwind
  and postcss configs), `devServer.port` 5000, and a "Compiled successfully" check. Verified: clean
  install, build, both suites, skeleton fails and solution passes.
- **NodeJS (defect, fixed):** the documented `npm test` runs both test files in one jest process and
  each requires `index.js`, so the second `app.listen(8000)` died with EADDRINUSE. `index.js` now
  listens only under `require.main === module`; stubs answer 501 instead of hanging (every skeleton
  test took a 5 s timeout); the statement's own test command is run on the solution in stage 6.
- **NestJS, Flask, FastAPI:** runtime pins, seeding carve-outs, per-suite commands, native error body
  (Nest), accepted fail-by-error mode for bare `pass` stubs, `main.py` path, no package-lock in tree.
- **React Native and React Native + TS:** verbatim `app.json`, `expo/` directory, headless boot smoke
  (`npx expo export --platform android`), seed exception, testID pitfall, deviation text.
- **SKILL.md:** seed override rule, boot smoke for Python/Node backends, statement "Already
  implemented" placement, sample size, statement test command run on the solution.

**Round 2 (same method):** NextJS, plain Python, plain ReactJS, ReactJS + Django, ReactJS + FastAPI and
standalone Spring Boot were generated and validated; all passed their gates. Defects fixed:
- `@Query` stub with named parameters crashed Spring Data at boot (whole skeleton could not start):
  every parameter must still appear in the stub JPQL; controller stubs now answer 501
  (`ResponseStatusException`); documented the `AbstractTest` limits (error-body reads, PUT/DELETE).
- Shared React: router `basename` fell back to `/undefined/` locally, so `npm start` rendered no route
  (now `'/'` when `REACT_APP_HASH` is unset); `App.css` was never imported; Constants.js line
  contradicted its own block; client-side logic must live inside the stubbed helper; URL-keyed mocks
  for multi-GET views; empty-state pinning pattern.
- NextJS: stubs answer 501 (empty bodies hung), `package-lock.json` removed from the tree, `app/`
  directory, response shape and seed overrides, mock call shapes. Plain Python: Python 3.10, `myapp/`
  layout, statement deviations. ReactJS + Django: 501 placeholder, trailing-slash URLs, one view for
  list+create. SKILL.md: two-half statement/Tasks/Testing template, stack-file override of the 501
  rule, per-half sample size.

ReactJS + Flask also passed (Flask boot smoke on the skeleton is import plus route registration,
requirements line placement, hidden test files ship in both trees, `App` exempt from tests).

ReactJS + NodeJS and classic Spring standalone were then generated and passed too. Fixes: the
pairing now has its own full `package.json` block (the standalone block said "no additions" yet the
pairing needs `cors` and a renamed test file); NodeJS `ready` promise and per-test table clearing,
mandatory boot smoke, pid-based db name; classic Spring: one consistent manual-context test snippet,
`-Dtest` class names, `GeneratedKeyHolder` for SQLite ids, DAO bean as the single allowed
substitution, no-seed override, `*.db` packaging removal.

All 23 stacks have now been rebuilt by generation at least once (Go at Easy/Medium/Hard).

## v8 — third QA round: template compliance against the HackerEarth references

Each stack below was diffed against the shipped reference zips in `~/Downloads/Download/Downloads`;
verification varied per stack, see the gaps noted.

- **Angular (UI did not load):** `index.html` now ships the reference `document.write` base-href script
  instead of `<base href="./">`, which left the route outlet empty when served at a sub-path with no
  trailing slash. Added a mandatory UI-loads gate (build plus headless Chrome render, AppModule wiring)
  because Jest never loads index.html/main.ts/AppModule. Pairings must import HttpClientModule.
- **Django:** added the reference `apps.py` `reverse` prefix shim (`/<REACT_APP_HASH>`),
  `X_FRAME_OPTIONS="*"`, `NOSNIFF=False`, rest_framework/simplejwt settings; ship a migrated
  `db.sqlite3`, xunit placeholder and (Easy) README; validate on Python 3.8; hidden tests import only
  names the skeleton keeps and use literal paths, not `reverse()`. Error 2002 itself was not reproduced.
- **Go:** `go test` runs `go vet` (non-constant format strings fail under go 1.24.3) and `sample_test.go`
  called helpers defined only in `main_test.go`. Test files are now self-contained with `sample`-prefixed
  names; added a test compile gate. Error 2002 itself was not seen; fixes follow what reproduced.
- **NextJS:** added the reference `run.sh` (`service mongod start`) plus `mongo`/`deploy` scripts,
  `next.config.js` `REACT_APP_HASH` assetPrefix/publicPath, reference `Constant.js`, `next/navigation`
  mock in `jest.setup.js`. Verified by `next build` only; mongod unavailable locally.
- **React family:** `reactts` tsconfig `types: [node, jest]` (fixes TS2688 on npm 6-8), added
  `setupTests.ts`; shared React documents why carets replace the references' exact pins (Babel 7.10.2
  crash, webpack 4.43 on Node 17+, TS Medium ERESOLVE), version-consistency rule and ship gate.

**v8 verification pass (full rebuilds from the md blocks, defects found and fixed):**
- Django Easy: the "same settings.py" instruction put a `Path` in `DATABASES NAME`, which Django 3.0.6
  rejects (every `manage.py` command crashed). Easy now uses `os.path.join(BASE_DIR, 'db.sqlite3')`.
- Go Hard: skeleton failed `golangci-lint` (`unused` writeJSON/writeError); `respond.go` now exports them.
- NextJS: the `tasks ? map : "No tasks"` stub never showed the empty state (empty array is truthy);
  rule added to use `items && items.length > 0`.
- Angular, React, ReactTS and the Flask/Node/Django pairings: rebuilt, all checks passed, no md changes.
- Not verified: Error 2002 itself (never seen), Go Medium, Django Medium, NextJS with `service mongod`.

**v8 React pin-to-pipeline (supersedes the React caret/React 16 rules above):** at the user's request the
React family now uses the pipeline's `_REACT_FRONTEND` / `_REACT_TS_PLAYBOOK` exact pins and
conventions (React 18.2.0, react-router-dom 6.22.3, createRoot, Bootstrap 5, webpack 4.43.0, babel
7.10.2, jest 26.6.3, no lockfile, localhost-active Constants.js). Version table added to `_index.md`
("Active frontend versions"). Verified on Node 16 (plain React: install, build, start, tests pass). Node 17+
needs `NODE_OPTIONS=--openssl-legacy-provider` for webpack and jest fails on Node 20/22 (Babel 7.10.2).
Known broken: the pipeline's TS set (ts-jest 29.1.2 with jest 26.6.3) fails ERESOLVE / transform error on
every Node; kept as pinned, TS questions ship `unvalidated` until the pins are changed.

## v9 — third QA round: recurring React / Angular / Django / Go / NextJS failures

Every claim was reproduced by a real build from the md blocks (fresh unzip, pinned toolchain).

**React family (Webpack / ReactDOM / package conflicts, UI does not load).** The pipeline's exact pins only
worked on Node 16. On Node 22 `npm run build` failed (`ERR_OSSL_EVP_UNSUPPORTED`), the dev server 404'd
`/bundle.js` (blank page) and jest collected 0 tests (`Requires Babel "^7.22.0"`). On Node 16 every test
logged `ReactDOM.render is no longer supported`. React + TS failed `npm install` with ERESOLVE.
- `_shared/react-frontend.md`: webpack 4.43.0 -> 4.47.0, @babel/core 7.10.2 -> 7.29.0,
  @testing-library/react 12.1.4 -> 13.4.0, @testing-library/dom 7.31.2 -> 8.20.1. Why-table, Node 16 + 22
  ship gate with headless-Chrome render and no `Warning:` lines, tests end on an awaited UI assertion.
- `reactts.md`: full verbatim package.json, jest 26.6.3 -> 29.7.0 + jest-environment-jsdom 29.7.0; removed
  the "known broken / ship unvalidated" rule. `_index.md` version table updated.
- `reactjs-django-sqlite3.md`: verbatim `settings.py` (see Django below). `reactjs.md`,
  `reactjs-springboot.md`: runtime wording, unversioned `/api/<resource>` mount.
- Verified on Node 16.20.2 and 22.23.3, plain `npm install`: reactjs Easy/Medium, reactts Easy, all 5 pairings.

**Django (Error 2002).** The "Easy uses the same settings as Medium/Hard, with edits" instruction crashed
every `manage.py` command (`NameError: timedelta`, `No module named 'sample_tests'`, `No module named
'rest_framework_simplejwt'`, duplicate `rest_framework` label). `django-sqlite3.md`,
`angular-django-sqlite3.md` and `reactjs-django-sqlite3.md` now ship verbatim `settings.py` blocks, placeholder
report files, a `0002_seed.py` for Easy, a `.gitignore` that no longer ignores shipped files, and a boot gate
run from a fresh unzip in a venv holding only the question's pins.

**Angular (UI does not load).** Not reproduced: boilerplate matches the references and renders directly and
behind an HE-style HTTPS prefix proxy. Blank pages occur for `/<hash>` without a trailing slash (equally for
the references). `angular.md`: fixed a broken code fence and a wrong base-href note; the UI-loads gate now
renders through that proxy and fails on console errors. `_shared/angular-backend.md`: pairings must run the
backend and show seeded rows; frontend field names must match backend JSON keys.

**Go (Error 2002).** `go.md`: validate as the platform does (`GOFLAGS=-mod=readonly GOPROXY=off
GOTOOLCHAIN=local`, `-count=1`, `go clean -testcache`, compare `go.mod`/`go.sum`). The old `-mod=mod` helper
hid a hidden-only compile failure (testify import under the Easy go.mod). New test rules: no `TestMain`,
names `TestMain<N>_`/`TestSample<N>_`, import allow-list, no ports. Error 2002 itself still not seen.

**NextJS (Mongo, UI not displayed).** `nextjs.md`: project dir `backend/` (was `app/`); new `utils/db.js`
(5 s fail-fast, shared connection promise; was a 40 s hang per request); `next.config.js` inlines
`REACT_APP_HASH` (browser bundle called `/undefined/api/...`); `mongoose.models.X ||` guard; mock every model
a test reaches; live smoke with docker mongod + `next dev` + headless Chrome is now mandatory.

Not verified: the HackerEarth platform itself (Error 2002 semantics, `service mongod start`, he-ide proxy),
Node 18/20, Python 3.7, Medium/Hard rebuilds of Django/Angular, React + TS Medium/Hard.

## v10 — fixes for the two unreproduced reports, plus gap closure (2026-10-15)

All verified by rebuilding from the md blocks. Details per stack below.

**Django Error 2002 (root cause found).** On Python 3.10/3.11 every django-nose question (Medium/Hard,
React + Django, Angular + Django) boots and the UI shows, but `manage.py test` dies before the first test
(`module 'collections' has no attribute 'Callable'`, nose 1.3.7). No report is written, so the platform reads
the shipped `tests="0"` placeholder. The "platform = Python 3.8" claim was inferred from the reference
author's laptop paths. `django-sqlite3.md`, `angular-django-sqlite3.md`, `reactjs-django-sqlite3.md`: settings
add `collections.Callable = collections.abc.Callable`; `NOSE_ARGS` anchor `--xunit-file` and `--where` to
`BASE_DIR`; Easy adds `TEST_OUTPUT_DIR`; Easy uses `DefaultRouter` and pairings serve a JSON message at `/`
(no yellow 404 page in the preview); JSON write views need `@csrf_exempt`. Runtime: pins work on 3.7
(pairings 3.6) to 3.11, never 3.12; validate on 3.8 AND 3.11. Boot gate checks report mtime and count, runs
twice, runs from another cwd, runs without `db.sqlite3`. SKILL.md Sections 4 and 12 now defer to a stack
file's "Shipped files" (Django ships `db.sqlite3` and the report placeholder).

**Go Error 2002 (startup race reproduced).** The reference `db.go` connects once and `log.Fatalf`s, so a
hidden run starting while MySQL is still booting, with no `hackerearth_db`, or with MySQL socket-only kills
the test binary and the report has `tests="1" errors="1"`. `go.md`: new verbatim `config/db.go` (same DSN,
waits up to 60 s, TCP then socket fallback, `CREATE DATABASE IF NOT EXISTS`, reuses the connection),
new "Database start-up and Error 2002" section and gate. Easy/Medium/Hard rebuilt; Hard mutants 6/6 killed.

**Angular (blank UI, reproduced with the references' own index.html).** `document.write` of
`location.href` as base breaks on `/<hash>` without a trailing slash, on reload of a routed page two levels
deep, and behind an unstripped proxy; live-reload websocket logged console errors; unknown routes left the
outlet empty. `angular.md`: new verbatim `index.html` (base = first path segment), `serve.options`,
`proxy.conf.js`, hash routing with `''`/`**` redirects, gate renders every URL variant with zero console
errors. `_shared/angular-backend.md`: verbatim `backend-url.ts`, per-backend URL shape (Django URLs end with
`/`), error callbacks. `angular-springboot.md`: CORS allows PATCH. Easy/Medium/Hard and both pairings
rebuilt; UI form POST returns 201 and persists on all URL variants.

**React gap closure.** The axios manual mock gains `isAxiosError`; reactts stubs must all be void so the
skeleton compiles; typed-mock rules. Verified on Node 16, 18, 20, 22 and npm 6: reactts Easy/Medium/Hard,
reactjs Easy/Hard, reactjs-springboot. Fresh installs resolve single react/react-dom/@babel/core/jest.

Not verified: the real HackerEarth platform (interpreter, test command, MySQL startup, IDE proxy), Node
16 on most Angular tiers, Hard tier of Angular pairings, Python 3.6 for standalone Django, pairing Medium/Hard
for React, concurrent sample+hidden runs on one Go database.

## Maintenance note

Add a new dated section here for every future change to this skill (new stack, rule change, bug
fix), following the pattern above: what changed, which file(s), and why (what symptom or feedback
it addresses). Keep entries scoped to `.claude/skills/fs-gen/` only.

## 2026-12-16 — platform v2 (FS upgrader) stacks, catalog 23 -> 28

Source: setter reference questions 41676 to 41683 (React + Node, FastAPI, Spring Boot, Go, .NET,
PHP, Rails; Flutter), downloaded with their statements and saved run configs.

- **New `stacks/_shared/v2-project.md`**: the v2 question model (existing app + numbered tickets,
  feature stubs with `TODO(<ID>)`, planted bugs with no marker), layout (`<project>/frontend|backend`,
  `tests/` + `sample_tests/` inside each half, in-memory store, no CORS, `/api/health`), README
  shape, v2 statement template (Technical Specifications / Business Rules / API Specifications /
  Tasks / Setup, Execution and Evaluation), `platform_config.json`, tier table, validation steps.
- **New `stacks/_shared/react-vite-frontend.md`**: React 19 + TypeScript 7 + Vite 8 + Vitest 5
  frontend shared by all seven references (verbatim `package.json`, `vite.config.ts` with the `/api`
  proxy, `tsconfig.json`, `vitest.setup.ts`, `main.tsx`), `fetch` + `vi.stubGlobal` test pattern.
- **Rewritten**: `reactjs-nodejs` (was `reactjs-nodejs-sqlite3`: now Fastify 5 + TS on Node 24),
  `reactjs-fastapi` (was `reactjs-fastapi-sqlite3`: Python 3.14, in memory), `reactjs-springboot`
  (Spring Boot 4.2, Java 25, in memory, MockMvc + fixed Clock).
- **New**: `reactjs-go` (Go 1.27 net/http), `reactjs-dotnet` (.NET 10 minimal APIs, xUnit,
  TestServer + FakeTimeProvider), `reactjs-php` (Slim 4, PHPUnit 13), `reactjs-rails` (Rails 8.1
  API-only without Active Record, RSpec), `flutter` (Flutter 3.50, `material_ui`, flutter_test).
- Verbatim blocks were generated by script from the reference files, not retyped.
- Deliberate deviations from the references: FastAPI sample command uses `pytest sample_tests`
  (the saved config's `pytest sample_test.py` collects nothing); .NET hidden command adds
  `--filter Category=Hidden` (the default also scores the sample tests); Spring keeps explicit
  `-Dtest=<Class>` (the prefilled `tests.**` form is unverified); the "every hidden test fails on
  the skeleton" gate stays (reference 41676 has 7 of 24 hidden tests passing on its starter).
- Verified locally (Node 22.23, Python 3.14 via uv): reference frontend and Node/FastAPI backends
  install, type-check and write their reports. Spring/Go/.NET/PHP/Rails/Flutter not run: no JDK
  (javac), Go, .NET, PHP, Ruby or Flutter toolchain on the authoring machine.
- Unchanged: v1 stacks, including `reactjs-django-sqlite3`, `reactjs-flask-sqlite3` and `reactjs`
  on the webpack frontend (no v2 reference for them yet).

### 2026-12-16 (later) — fixes from generating one Medium question per v2 stack

- All 8 v2 stacks were generated and run on real toolchains; stale "Not run locally" notes replaced.
- `reactjs-springboot.md`: test commands use `mvn clean test` (old Surefire reports leaked into the next
  run's `xunitreport.xml`: 19 results instead of 3); the `tests.**` filter is now verified.
- `reactjs-go.md`: corrected to the reference (`NewStore()` is empty, the clock is set with `SetClock`).
- `reactjs-fastapi.md`: `pytest.ini` comment no longer names a reference file; errors are always `{"detail"}`.
- `_shared/v2-project.md`: past dates for expired seed rows, more never-ship entries, Flutter test split and
  README/statement variant, PHP storage line, bug-test rule, proxy check when port 8000 is busy.
- One TODO wording everywhere; stub examples no longer point at the README.
- Open: whether the platform still writes the Flutter report when `flutter test` exits 1.

## 2026-12-17 — catalog 28 -> 8 (v2 stacks only)

Kept only the eight platform v2 stacks: `reactjs-nodejs`, `reactjs-fastapi`, `reactjs-springboot`,
`reactjs-go`, `reactjs-dotnet`, `reactjs-php`, `reactjs-rails`, `flutter`. The 20 v1 stack files and
the v1-only shared files (`_shared/react-frontend.md`, `_shared/angular-backend.md`) were removed
from the repo (a local backup exists outside it). The Python pipeline was removed from the repo the
same day; this skill is now the only generator. `_index.md` rewritten,
`SKILL.md` description, catalog count and examples updated, dangling links to removed files dropped.

## 2026-12-22 — fixes from the fs-upgrade pilot (3 ports, all verified)

- `_shared/v2-project.md`: FastAPI errors are always `{"detail"}` (matches `reactjs-fastapi.md`; the
  shared rule contradicted it); bug tickets count toward the tier ticket totals; feature tickets need
  3+ hidden tests, bug tickets 2+; hidden tests use dates well away from the seed's relative dates.
- `_shared/react-vite-frontend.md` `request()`: JSON content type only when there is a body (Fastify
  rejected body-less POSTs with `FST_ERR_CTP_EMPTY_JSON_BODY`, reproduced; mocked tests could not
  catch it); reads a string FastAPI `detail`; warning that jsdom's HTML form validation silently
  blocks submits on inputs with `min`/`max`/`required`/`pattern`.
- `reactjs-nodejs.md`: Fastify schema failures do not use `{error: "<message>"}`; validate in the
  handler when the statement promises an exact 400 message.
