# Stack registry

Every supported stack has one file in this directory. To generate a question, the orchestrator
reads exactly one row's file plus `_shared/v2-project.md`, and for React pairings also
`_shared/react-vite-frontend.md`, and nothing else. Adding a stack means adding a row here and a new
file next to these.

**Total active stacks: 8** (single source of truth; this table is the catalog). When you add or
remove a row, update this number, the number in `SKILL.md` ("Today's catalog"), and add a
`CHANGELOG.md` entry ("catalog N -> M"). Check for drift with:
`grep -c '^| `' stacks/_index.md; ls stacks/*.md | grep -vc _index` (both must print the Total).

| Slug | Display name | Group | File | Shared files |
|---|---|---|---|---|
| `reactjs-nodejs` | ReactJS + NodeJS (Fastify, in memory) | React + backend | `reactjs-nodejs.md` | `react-vite-frontend.md` + `v2-project.md` |
| `reactjs-fastapi` | ReactJS + FastAPI (in memory) | React + backend | `reactjs-fastapi.md` | `react-vite-frontend.md` + `v2-project.md` |
| `reactjs-springboot` | ReactJS + Spring Boot (in memory) | React + backend | `reactjs-springboot.md` | `react-vite-frontend.md` + `v2-project.md` |
| `reactjs-go` | ReactJS + Go (net/http, in memory) | React + backend | `reactjs-go.md` | `react-vite-frontend.md` + `v2-project.md` |
| `reactjs-dotnet` | ReactJS + .NET (ASP.NET Core 10, in memory) | React + backend | `reactjs-dotnet.md` | `react-vite-frontend.md` + `v2-project.md` |
| `reactjs-php` | ReactJS + PHP (Slim 4) | React + backend | `reactjs-php.md` | `react-vite-frontend.md` + `v2-project.md` |
| `reactjs-rails` | ReactJS + Ruby on Rails (API only, in memory) | React + backend | `reactjs-rails.md` | `react-vite-frontend.md` + `v2-project.md` |
| `flutter` | Flutter (Dart, web + mobile) | single half | `flutter.md` | `v2-project.md` |

Status: all 8 rows above are active and supported today. Nothing else is supported; see
`SKILL.md` Section 10 for what to do when a request names a stack not on this list. (The retired v1
stacks, such as Flask, Django, Angular and plain React, are retired and not in this repo.)

## Platform v2 format

All eight follow the platform v2 format from setter references 41676 to 41683: a brownfield app
with numbered tickets, `tests/` + `sample_tests/` inside the project, in-memory data, a README, the
v2 statement and a `platform_config.json`. React pairings use React 19, TypeScript, Vite 8 and
Vitest 5 (pins in `_shared/react-vite-frontend.md`); backend pins live in each stack's own file.

When adding a new stack later: create `stacks/<slug>.md` following the shape of an existing file
(same top-level headings: file structure, exact dependency pins, stub convention, tests, difficulty
tiers, problem statement deviations if any, test command), add one row to the table above, and, if
it is a React pairing, have it reference `_shared/react-vite-frontend.md` instead of repeating the
frontend content.
