# Shared frontend: React 19 + TypeScript + Vite + Vitest (platform v2)

Used by every `Format: v2` React pairing: `reactjs-nodejs`, `reactjs-fastapi`, `reactjs-springboot`,
`reactjs-go`, `reactjs-dotnet`, `reactjs-php`, `reactjs-rails`. Read `_shared/v2-project.md` first.
(The older v1 webpack/Jest frontend is retired.)

Source: the frontends of references 41676 to 41682. All seven share these config files
byte-for-byte except the `name` in `package.json` and one extra proxy entry in 41679. Verified
2026-12-16 on Node 22.23 (platform: `node@24`): clean `npm install`, `npx tsc --noEmit`,
`npm run test:sample` and `npm test` writing `xunittest-report.xml`.

## File structure

```
frontend/
  index.html
  package.json
  tsconfig.json
  vite.config.ts
  vitest.setup.ts
  src/
    main.tsx            # verbatim
    vite-env.d.ts       # verbatim
    styles.css          # plain CSS, infrastructure
    api.ts              # types + the fetch layer + formatters: infrastructure, complete
    App.tsx             # the shell: loads data, holds state, renders components: complete
    components/
      <Feature>.tsx     # one file per frontend ticket (stubbed), plus any finished ones
  tests/                # hidden: one <feature>.test.tsx per component ticket
  sample_tests/         # sample: one small file
```

No router, no UI library, no axios, no state library: React state plus `fetch`.

## Verbatim files

`package.json`: copy verbatim; change only `name` to `<project>-frontend`.

```json
{
  "name": "event-rsvp-frontend",
  "private": true,
  "type": "module",
  "scripts": {
    "start": "vite --host 0.0.0.0 --port 5000 --strictPort",
    "build": "vite build",
    "typecheck": "tsc --noEmit",
    "test": "vitest run --dir tests --reporter=junit --outputFile=xunittest-report.xml",
    "test:sample": "vitest run --dir sample_tests --reporter=junit --outputFile=xunittest-report.xml"
  },
  "dependencies": {
    "react": "^19.3.1",
    "react-dom": "^19.3.1"
  },
  "devDependencies": {
    "@testing-library/jest-dom": "^8.0.0",
    "@testing-library/react": "^16.3.3",
    "@testing-library/user-event": "^14.6.14",
    "@types/react": "^19.3.3",
    "@types/react-dom": "^19.3.0",
    "@vitejs/plugin-react": "^6.3.1",
    "jsdom": "^31.0.1",
    "typescript": "^7.0.2",
    "vite": "^8.4.2",
    "vitest": "^5.1.2"
  }
}
```

`vite.config.ts`: copy verbatim. Add a second proxy entry only when the backend serves a non-`/api`
path the browser must reach (41679 adds `'/r': 'http://localhost:8000'` for short-link redirects).

```ts
import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

// The API runs on port 8000 in the same workspace: the dev server forwards /api to it, so the
// app calls relative URLs and never needs CORS or the preview hostnames.
export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 5000,
    allowedHosts: true,
    proxy: { '/api': 'http://localhost:8000' },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./vitest.setup.ts'],
  },
});
```

`vitest.setup.ts`, `tsconfig.json`, `src/main.tsx`, `src/vite-env.d.ts`: copy verbatim.

```ts
import '@testing-library/jest-dom/vitest';
```

```json
{
  "compilerOptions": {
    "target": "ES2023",
    "lib": ["ES2023", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "moduleResolution": "bundler",
    "jsx": "react-jsx",
    "strict": true,
    "noEmit": true,
    "skipLibCheck": true,
    "types": ["vitest/globals", "@testing-library/jest-dom"]
  },
  "include": ["src", "tests", "sample_tests", "vite.config.ts", "vitest.setup.ts"]
}
```

```tsx
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './App';
import './styles.css';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
```

```ts
/// <reference types="vite/client" />
```

`index.html`: verbatim except the `<title>`.

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Event RSVP</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

## `src/api.ts` (pattern)

Types mirror the backend's JSON exactly (snake_case field names as the API sends them). One
`request<T>()` helper calls the relative `/api` path (the Vite proxy forwards it), throws `ApiError`
with the status and the backend's `error` (or `message`/`detail`) text, and the `api` object has one
method per endpoint. Shared formatters (`formatInr`, `formatWhen`, ...) that tests rely on live here,
complete, and the statement names them ("Use `formatInr` from `src/api.ts`"). Example (41676):

```ts
// The API is on port 8000; vite.config.ts forwards /api to it.
export interface EventView {
  id: string;
  title: string;
  starts_at: string;
  capacity: number;
  seats_taken: number;
  seats_left: number;
  waitlisted: number;
}

export interface RsvpRequest {
  name: string;
  email: string;
  guests: number;
}

export interface Rsvp extends RsvpRequest {
  status: 'confirmed' | 'waitlisted';
  seq: number;
}

/** The API's error, with its HTTP status (400 invalid, 404 no event, 409 already registered). */
export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    // Only bodies get a JSON content type: Fastify rejects an empty JSON body (FST_ERR_CTP_EMPTY_JSON_BODY).
    headers: init?.body ? { 'Content-Type': 'application/json' } : undefined,
    ...init,
  });
  const body = await response.json();
  // {"error"} on most stacks, a string {"detail"} on FastAPI (its 422 detail is a list: use the fallback).
  const message = body.error ?? body.message ?? (typeof body.detail === 'string' ? body.detail : undefined);
  if (!response.ok) throw new ApiError(response.status, message ?? 'Request failed');
  return body as T;
}

// Do not put min/max/required/pattern on an input whose invalid value a test submits: jsdom applies
// HTML form validation and silently blocks the submit, so the test fails with no visible reason.
export const api = {
  events: () => request<EventView[]>('/events'),
  rsvps: (eventId: string) => request<Rsvp[]>(`/events/${eventId}/rsvps`),
  rsvp: (eventId: string, rsvp: RsvpRequest) =>
    request<Rsvp>(`/events/${eventId}/rsvps`, { method: 'POST', body: JSON.stringify(rsvp) }),
  cancel: (eventId: string, email: string) =>
    request<{ promoted: Rsvp[] }>(`/events/${eventId}/rsvps/${encodeURIComponent(email)}`, { method: 'DELETE' }),
};

export const formatWhen = (iso: string) =>
  new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Kolkata' }).format(
    new Date(iso),
  );
```

## Stub convention (component tickets)

The component's props are typed and final; the body voids each prop and returns `null`:

```tsx
import type { EventView, Rsvp } from '../api';

// TODO(RSV-204): the attendee list with cancel buttons. The acceptance criteria are in the question description.
export function AttendeeList({
  event,
  rsvps,
  onCancel,
}: {
  event: EventView;
  rsvps: Rsvp[] | null;
  onCancel: (email: string) => Promise<void>;
}) {
  void event;
  void rsvps;
  void onCancel;
  return null;
}
```

`App.tsx` is complete in both trees and already
renders every ticket component with real props, so the solution only touches component files and
the stub still compiles (`tsc --noEmit` passes on the skeleton).

## Tests

- Vitest globals (`test`, `expect`, `vi`, `afterEach`) with Testing Library; `@testing-library/jest-dom`
  matchers come from `vitest.setup.ts`.
- Render the component under test directly with props (not the whole `App`), drive it with
  `userEvent`, query by role, label or text, the exact strings the statement gives (`getByRole('button',
  { name: 'Send RSVP' })`, `getByLabelText('Email')`, `aria-label="Categories"` lists, `role="alert"` and
  `role="status"` messages).
- Mock the network with `vi.stubGlobal('fetch', vi.fn(async () => Response.json(body, { status })))`
  and `afterEach(() => vi.unstubAllGlobals())`; assert the request too
  (`expect(fetchMock).toHaveBeenCalledWith('/api/...', expect.objectContaining({ method: 'POST' }))`)
  when the ticket is about what is sent. A never-resolving fetch
  (`new Promise<Response>((resolve) => (release = resolve))`) pins "disabled while in progress".
- Every hidden test fails on the `return null` stub (it queries something the stub never renders);
  a test of the stub's own absence (`queryBy... toBeNull`) is never enough on its own.
- Hidden test names start with the ticket id; sample test file is small (1 to 3 tests). Example
  sample file (41676):

```tsx
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { RsvpForm } from '../src/components/RsvpForm';

const event = {
  id: 'react-meetup',
  title: 'React Bengaluru Meetup',
  starts_at: '2027-01-16T10:00:00+05:30',
  capacity: 5,
  seats_taken: 2,
  seats_left: 3,
  waitlisted: 0,
};

afterEach(() => vi.unstubAllGlobals());

test('confirms an RSVP', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => Response.json({ name: 'Ravi', email: 'ravi@example.com', guests: 0, status: 'confirmed' }, { status: 201 })));
  render(<RsvpForm event={event} onDone={() => {}} />);
  await userEvent.type(screen.getByLabelText('Name'), 'Ravi');
  await userEvent.type(screen.getByLabelText('Email'), 'ravi@example.com');
  await userEvent.click(screen.getByRole('button', { name: 'Send RSVP' }));
  expect(await screen.findByRole('status')).toHaveTextContent("You're in! See you at React Bengaluru Meetup.");
});
```

## Commands (for the README and the platform config)

| | Command |
|---|---|
| Install | `npm install` |
| Start | `npm start` (Vite on `0.0.0.0:5000`, strict port) |
| Hidden tests | `npm test` → `xunittest-report.xml` |
| Sample tests | `npm run test:sample` → `xunittest-report.xml` |
| Type check | `npx tsc --noEmit` |

Platform config: `framework: React`, `environment: node@24`, `base: node`, `source: frontend`, port
5000, `pages: {}` (see `_shared/v2-project.md` section 6).

Statement lines: "Framework: ReactJS 19, TypeScript, Vite", "Testing Framework: Vitest", "Port: `5000`".
