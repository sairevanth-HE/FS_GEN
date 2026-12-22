# Stack: ReactJS + NodeJS (Fastify, TypeScript, in memory)

- Slug: `reactjs-nodejs` (was `reactjs-nodejs-sqlite3`, the v1 SQLite/Express/webpack pairing; retired 2026-12-16)
- Format: v2. Read `_shared/v2-project.md` (question model, layout, README, statement, config) and
  `_shared/react-vite-frontend.md` (the whole `frontend/` half) first; this file is the backend half.
- Reference: setter question 41676 "[ReactJS + NodeJS] Event RSVP" (Hard).
- Runtime: Node 24 runs the `.ts` files directly (type stripping): no build step, no `tsc`, no
  `ts-node`. Verified on Node 22.23 (type stripping is on by default from 22.18), clean install,
  sample and hidden suites write `xunittest-report.xml`.
- Statement: "Framework: Node.js 24, Fastify 5, TypeScript". README stack line:
  "Node.js 24 · Fastify 5 · TypeScript. Node runs the `.ts` files directly; there is no build step."

## Backend file structure

```
backend/
  package.json
  src/
    server.ts       # listens on 0.0.0.0:8000 (verbatim shape)
    app.ts          # buildApp(store = Store.withSamples()): Fastify routes + JSON schemas; complete
    store.ts        # in-memory store class with static withSamples(); complete
    <logic>.ts      # one module per backend ticket group: the stubbed functions (capacity.ts)
  tests/<feature>.test.ts         # hidden
  sample_tests/<feature>.test.ts  # sample
```

Imports between `.ts` files use the `.ts` extension (`import { buildApp } from './app.ts'`) and
`import type` for types (type stripping cannot elide value-less imports otherwise). No enums, no
namespaces, no parameter properties (not strippable).

## `package.json` (verbatim; change only `name` to `<project>-api`; add no dependency)

```json
{
  "name": "event-rsvp-api",
  "private": true,
  "type": "module",
  "engines": { "node": ">=24" },
  "scripts": {
    "start": "node src/server.ts",
    "test": "node --test --test-reporter=junit --test-reporter-destination=xunittest-report.xml --test-reporter=spec --test-reporter-destination=stdout \"tests/**/*.test.ts\"",
    "test:sample": "node --test --test-reporter=junit --test-reporter-destination=xunittest-report.xml --test-reporter=spec --test-reporter-destination=stdout \"sample_tests/**/*.test.ts\""
  },
  "dependencies": {
    "fastify": "^5.12.8"
  }
}
```

## Infrastructure (patterns from the reference)

`src/server.ts`:

```ts
import { buildApp } from './app.ts';

const app = buildApp();
await app.listen({ host: '0.0.0.0', port: 8000 });
console.log('Event RSVP API on http://0.0.0.0:8000');
```

`src/app.ts`: `buildApp()` takes the store as a defaulted parameter, registers every route with a
JSON schema on bodies (`additionalProperties: false`, min/max), returns 404 `{error}` for unknown
ids and 409 for conflicts, and never calls `listen`. A schema failure replies with Fastify's own
`{statusCode, code, error: "Bad Request", message}`, not `{error: "<message>"}`: when the statement
promises an exact 400 message, check that field in the handler and send `{ error }` yourself:

```ts
// Event RSVP API (Fastify). Node 24 runs this TypeScript directly (type stripping): no build.
import Fastify from 'fastify';
import { EventStore, type Rsvp } from './store.ts';

const rsvpBody = {
  type: 'object',
  required: ['name', 'email', 'guests'],
  additionalProperties: false,
  properties: {
    name: { type: 'string', minLength: 1, maxLength: 80 },
    email: { type: 'string', format: 'email' },
    guests: { type: 'integer', minimum: 0, maximum: 4 },
  },
} as const;

export function buildApp(store = EventStore.withSamples()) {
  const app = Fastify();

  app.get('/api/health', async () => ({ status: 'ok' }));

  app.get('/api/events', async () => store.list());

  app.get<{ Params: { id: string } }>('/api/events/:id', async (request, reply) => {
    const event = store.get(request.params.id);
    if (!event) return reply.code(404).send({ error: 'event not found' });
    return event;
  });

  app.get<{ Params: { id: string } }>('/api/events/:id/rsvps', async (request, reply) => {
    const rsvps = store.rsvps(request.params.id);
    if (!rsvps) return reply.code(404).send({ error: 'event not found' });
    return rsvps;
  });

  app.post<{ Params: { id: string }; Body: Omit<Rsvp, 'status' | 'seq'> }>(
    '/api/events/:id/rsvps',
    { schema: { body: rsvpBody } },
    async (request, reply) => {
      const event = store.get(request.params.id);
      if (!event) return reply.code(404).send({ error: 'event not found' });
      const result = store.rsvp(event.id, request.body);
      if ('error' in result) return reply.code(409).send(result);
      return reply.code(201).send(result);
    },
  );

  app.delete<{ Params: { id: string; email: string } }>(
    '/api/events/:id/rsvps/:email',
    async (request, reply) => {
      const event = store.get(request.params.id);
      if (!event) return reply.code(404).send({ error: 'event not found' });
      const result = store.cancel(event.id, decodeURIComponent(request.params.email));
      if ('error' in result) return reply.code(404).send(result);
      return reply.code(200).send(result);
    },
  );

  return app;
}
```

## Stub convention

Feature tickets live in a logic module the store or routes already call. Each stubbed function:
`// TODO(<ID>): <one line>. Rules in the question description.`, then `void` every
parameter, `// Write your implementation here.`, and a neutral return of the right type that is
NOT a correct answer for any hidden test (the reference's `return 'waitlisted'` made 7 hidden tests
pass on the starter: do not repeat it; prefer `throw new Error('<fn> is not implemented yet')` when
no neutral value exists). Reference stub module:

```ts
import type { Rsvp } from './store.ts';

// TODO(RSV-201): seats used by the confirmed RSVPs.
// Rules in the question description.
export function seatsTaken(rsvps: Rsvp[]): number {
  void rsvps;

  // Write your implementation here.
  return 0;
}

// TODO(RSV-201): "confirmed" or "waitlisted" for a new RSVP
// bringing `guests` guests.
export function decideStatus(
  capacity: number,
  rsvps: Rsvp[],
  guests: number
): Rsvp['status'] {
  void capacity;
  void rsvps;
  void guests;

  // Write your implementation here.
  return 'waitlisted';
}

// TODO(RSV-202): move whoever now fits off the waitlist.
// Mutates the RSVPs it promotes and returns them,
// in the order they were promoted.
// Rules in the question description.
export function promote(
  capacity: number,
  rsvps: Rsvp[]
): Rsvp[] {
  void capacity;
  void rsvps;

  // Write your implementation here.
  return [];
}
```

## Tests (`node:test`, in process)

`import { test } from 'node:test'; import assert from 'node:assert/strict';`, a fresh `buildApp()`
per test, `app.inject({ method, url, payload })`, assert `statusCode` and `response.json()`. Hidden
test names `'<ID>: ...'`; pure logic functions may be tested directly. Reference sample file:

```ts
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { buildApp } from '../src/app.ts';

test('lists the sample events soonest first', async () => {
  const app = buildApp();
  const response = await app.inject({ method: 'GET', url: '/api/events' });
  assert.equal(response.statusCode, 200);
  assert.deepEqual(
    response.json().map((e: { id: string }) => e.id),
    ['react-meetup', 'berlin-remote', 'rust-workshop'],
  );
});

test('confirms an RSVP when there is room', async () => {
  const app = buildApp();
  const response = await app.inject({
    method: 'POST',
    url: '/api/events/rust-workshop/rsvps',
    payload: { name: 'Ravi', email: 'ravi@example.com', guests: 0 },
  });
  assert.equal(response.statusCode, 201);
  assert.equal(response.json().status, 'confirmed');
});
```

## Platform config (backend)

`framework: Node`, `environment: node@24`, `base: node`, `source: backend`, port 8000.

| | Command |
|---|---|
| build | `npm install` |
| deploy | `npm start` |
| tests | `npm test` |
| sample_tests | `npm run test:sample` |
| xmlpath | `xunittest-report.xml` |
