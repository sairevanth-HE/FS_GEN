---
name: fs-upgrade
description: Upgrade existing HackerEarth full-stack questions to the current platform v2 format and pins. Detects each question's stack, format (v1 or v2) and versions, then bumps pins on v2 questions or ports v1 questions to the matching v2 stack through fs-gen, keeping the domain, entities and core rule, and verifies the result by running the question's own platform commands. Use when asked to upgrade, migrate, modernise or port old full-stack questions, or to report which questions are out of date.
---

# fs-upgrade

Takes existing questions, works out what they are, and brings them to the current format. The
target spec is the `fs-gen` skill: its stack files and `_shared/v2-project.md` define "current".
This skill never defines versions of its own.

## Input

A question folder (`skeleton/`, `solution/`, `design.json`, and `problem_statement.md` when it
exists; many v1 outputs have none, and `design.json` plus the code is enough), a setter project
folder or its zip. A question without a working solution cannot be verified: write the solution
first and say so in the report, or stop.

## Step 1: Detect (script, no judgement)

```
python3 -I .claude/skills/fs-upgrade/scripts/detect.py <question>...      # add --json for machine output
python3 -I .claude/skills/fs-upgrade/scripts/detect.py --self-test         # after editing fs-gen pins
```

Each row gives `format`, `stack`, `target` (the v2 slug, or None) and `action`:

| Action | Meaning | What to do |
|---|---|---|
| `up to date` | v2, every pin matches fs-gen | Nothing. |
| `bump pins` | v2, some pins differ (`drift` lists them) | Step 2a. |
| `port` | v1 with a v2 stack of the same pair | Step 2b. |
| `port + new frontend` | v1 backend-only; v2 needs a React half | Step 2b, and design a frontend over the kept endpoints. |
| `no v2 target: report only` | Django, Flask, Angular, Vue, Next, classic Spring, ... | Do not convert. List it for a product decision. |
| `skip` | No code found (failed or empty output) | List it. |

## Step 2a: Bump pins (v2 question)

Copy the question to its output folder (below). Replace each manifest's pins with the fs-gen
verbatim block for that stack (keep only the project-name fields), apply the stack file's notes
for the new versions, reinstall, then Step 3. Do not change tickets or tests unless a new version
forces it, and record every such change.

## Step 2b: Port (v1 question to v2)

A port is a regeneration with a fixed design, not a file conversion. Run it as one fs-gen
question-worker per question (at most 4 at a time, as in fs-gen) with these inputs fixed:

1. **Carry over** from the old question, reading `design.json`, `problem_statement.md` and the
   solution code (the code wins where they disagree): title and domain, entities and fields, the
   core business rule, the endpoints, edge cases and the logic-complexity items.
2. **Keep the difficulty.** Use fs-gen's v2 tier for it (ticket count, bug count, test counts).
3. **Map to v2 tickets.** Plain CRUD the old question asked for becomes the existing, working app;
   the core rule and logic-complexity items become the feature tickets; the planted bug(s) go into
   behaviour the existing app already has. v1 questions have no bugs, so every bug is new and goes
   in `added`; a real defect found in the source (for example times compared as text) makes a good
   one. Fill any missing ticket from the old edge cases before inventing anything; a small invented
   feature is allowed when a ticket needs real logic, and goes in `added`.
   - **Existing-app consequences.** A hidden test must fail on the skeleton, so the source's tests
     of plain CRUD cannot stay hidden tests: keep the behaviour, describe it in the statement's API
     section, and list those tests in `dropped`. Stubs that throw make their endpoints answer 500
     in the skeleton until the ticket is done; that is expected.
   - **Error messages.** Keep the source's exact messages where the target stack returns 400 with
     `{"error"}`. On FastAPI, body-shape failures become its own 422 and the custom wording goes in
     `changed`; rule failures stay `HTTPException` with the source's message.
   - **Screens.** v2 has no router: merge the source's create/edit/detail pages into components on
     one page, and drop the ones over the ticket cap (in `dropped`).
   - **Source contradictions.** Where the source's code, design and tests disagree, the code wins
     only after you run it; record the conflict and your choice in `source_notes`.
4. **New frontend** (backend-only sources): the frontend tickets use the kept endpoints only.
5. Follow fs-gen for everything else (layout, verbatim files, statement, README,
   `platform_config.json`, packaging gates).
6. **Parallel workers.** Each worker keeps its scratch files in `<scratchpad>/<output folder name>/`,
   never a generic name such as `fe/`. Before picking a ticket prefix and hundreds digit, read the
   ones already used in `generated/**/design.json`; the orchestrator gives each worker in a batch a
   different hundreds digit up front.

## Step 3: Verify (script)

```
python3 -I .claude/skills/fs-upgrade/scripts/verify.py <output question>
```

Runs the question's own `platform_config.json` build and evaluate commands on fresh copies of
`skeleton/` and `solution/` (sourcing `~/toolchains/env.sh` when present) and reads the JUnit
reports. Gates: the solution passes every hidden and sample test, and the skeleton passes no
hidden test. Python halves run in a venv on the pinned version through `uv` (the first line says
which; a WARNING there means the pin was not available). Exit 0 only when all gates pass; on
failure it prints the command logs.

verify.py is necessary, not sufficient: it does not check tier test counts, verbatim files,
skeleton/solution file parity, boot (`/api/health`, the Vite proxy) or `tsc`. The fs-gen gates
still apply and the worker runs them.

## Output and report

- Write to `generated/upgraded/<target>-<difficulty>-<4 hex>/`, never over the source, so a
  question in live use keeps its old version until someone swaps it in on the platform.
- Add `upgrade.json` next to `design.json`:
  - `source`: path or setter id;
  - `detect`: the Step 1 row;
  - `carried`: one entry per old endpoint, entity, core rule and edge case, saying where it went
    (`existing app`, a ticket ID or a test name) or `dropped` with a reason;
  - `changed`: behaviour kept but altered (status codes, error wording, merged screens, storage);
  - `added`: anything new (bugs, a frontend, tickets or features not from the source);
  - `dropped`: source tests, screens or behaviour not carried, each with a reason;
  - `source_notes`: defects or contradictions found in the source and what was decided;
  - `verify`: the Step 3 gates.
- An upgraded question is a new question for scoring purposes: test counts, difficulty
  calibration and the bug model change, so old and new candidate scores are not comparable.

## Rules

- Never edit the source question.
- Never port a `no v2 target` question by picking a different backend on your own; that is a
  product decision.
- Anything `dropped` in `carried` needs a human look before the question ships.
