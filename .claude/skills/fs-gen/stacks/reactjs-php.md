# Stack: ReactJS + PHP (Slim 4, PHP 8.4+, in memory)

- Slug: `reactjs-php`
- Format: v2. Read `_shared/v2-project.md` and `_shared/react-vite-frontend.md` first; this file is
  the backend half.
- Reference: setter question 41681 "[ReactJS + PHP] Helpdesk SLAs" (Hard).
- Runtime: PHP 8.6 platform image (`php@8.6`), `composer.json` requires `php >= 8.4`; Slim 4 +
  slim/psr7; PHPUnit 13. Verified
  2026-12-16 on PHP 8.5.8 (not 8.6): a generated Medium question installed, booted and passed every gate. Ship
  `unvalidated` only when the toolchain is missing.
- Statement: "Language: PHP 8.4", "Framework: Slim 4", "Testing Framework: PHPUnit",
  "Data Storage: `backend/src/<Store>.php` (a JSON file in the system temp folder)". README stack
  line: "PHP 8.4 · Slim 4 · PHPUnit".

## Backend file structure

```
backend/
  composer.json            # verbatim except name/description/namespace
  public/index.php         # front controller: store + now, App::create(...)->run(); complete
  src/
    App.php                # App::create(Store $store, DateTimeImmutable $now): SlimApp; complete
    <Store>.php            # JSON-file store (php -S is one process per request); complete
    <Logic>.php            # final class with the stubbed ticket methods (Sla.php)
  tests/<Feature>Test.php            # hidden
  sample_tests/<Feature>SampleTest.php  # sample
```

Every PHP file starts `<?php` + `declare(strict_types=1);`. Namespace `<Project>\` maps to `src/`
(PSR-4). "Now" is passed in (`App::create($store, $now)`, `isBreached($ticket, $now)`), never read
inside logic, so tests pin it.

## Verbatim files

`composer.json` (change only `name`, `description` and the PSR-4 namespace):

```json
{
    "name": "acme/helpdesk",
    "description": "Support tickets with response-time targets (SLAs)",
    "type": "project",
    "require": {
        "php": ">=8.4",
        "slim/slim": "^4.16",
        "slim/psr7": "^1.8"
    },
    "require-dev": {
        "phpunit/phpunit": "^13.5"
    },
    "autoload": {
        "psr-4": { "Helpdesk\\": "src/" }
    },
    "config": {
        "sort-packages": true
    }
}
```

`public/index.php` (change only the namespace, store class, file name and comment):

```php
<?php
// Helpdesk API. `php -S 0.0.0.0:8000 -t public` serves it on port 8000.
declare(strict_types=1);

require __DIR__ . '/../vendor/autoload.php';

use Helpdesk\App;
use Helpdesk\TicketStore;

// The built-in server is one process per request, so tickets are kept in a JSON file.
$store = new TicketStore(sys_get_temp_dir() . '/helpdesk-tickets.json');
App::create($store, new DateTimeImmutable('now', new DateTimeZone('Asia/Kolkata')))->run();
```

## Infrastructure (pattern)

`src/App.php`: Slim app with body parsing and error middleware, a `$json` responder
(`JSON_THROW_ON_ERROR | JSON_UNESCAPED_SLASHES`), 400/404 `{error}` bodies, a `$view` closure that
decorates rows with computed fields from the logic class:

```php
<?php
declare(strict_types=1);

namespace Helpdesk;

use DateTimeImmutable;
use Psr\Http\Message\ResponseInterface as Response;
use Psr\Http\Message\ServerRequestInterface as Request;
use Slim\App as SlimApp;
use Slim\Factory\AppFactory;

final class App
{
    /** The Slim app over `store`, with `now` as the current time (tests pass a fixed one). */
    public static function create(TicketStore $store, DateTimeImmutable $now): SlimApp
    {
        $app = AppFactory::create();
        $app->addBodyParsingMiddleware();
        $app->addErrorMiddleware(false, true, true);
        $sla = new Sla();

        $json = static function (Response $response, mixed $body, int $status = 200): Response {
            $response->getBody()->write(json_encode($body, JSON_THROW_ON_ERROR | JSON_UNESCAPED_SLASHES));
            return $response->withHeader('Content-Type', 'application/json')->withStatus($status);
        };

        $view = static fn (array $ticket): array => $ticket + [
            'due_at' => $sla->dueAt(new DateTimeImmutable($ticket['created_at']), $ticket['priority'])->format(DATE_ATOM),
            'breached' => $sla->isBreached($ticket, $now),
            'escalation' => $sla->escalation($ticket, $now),
        ];

        $app->get('/api/health', fn (Request $q, Response $r) => $json($r, ['status' => 'ok']));

        $app->get('/api/tickets', function (Request $q, Response $r) use ($store, $json, $view) {
            return $json($r, array_map($view, $store->all()));
        });

        $app->post('/api/tickets', function (Request $q, Response $r) use ($store, $json, $view, $now) {
            $body = (array) $q->getParsedBody();
            $subject = trim((string) ($body['subject'] ?? ''));
            $priority = (string) ($body['priority'] ?? '');
            if ($subject === '' || !in_array($priority, Sla::PRIORITIES, true)) {
                return $json($r, ['error' => 'subject and a valid priority are required'], 400);
            }
            return $json($r, $view($store->add($subject, $priority, $now)), 201);
        });

        $app->post('/api/tickets/{id}/respond', function (Request $q, Response $r, array $args) use ($store, $json, $view, $now) {
            $ticket = $store->respond((int) $args['id'], $now);
            return $ticket === null
                ? $json($r, ['error' => 'ticket not found'], 404)
                : $json($r, $view($ticket));
        });

        $app->get('/api/tickets/breached', function (Request $q, Response $r) use ($store, $json, $view, $sla, $now) {
            return $json($r, array_map($view, $sla->breached($store->all(), $now)));
        });

        $app->get('/api/report', function (Request $q, Response $r) use ($store, $json, $sla, $now) {
            return $json($r, $sla->report($store->all(), $now));
        });

        return $app;
    }
}
```

## Stub convention

`// TODO(<ID>): <one line>. Rules in the question description.` above each method; the body
returns a neutral, type-correct value (`return $createdAt;`, `return false;`, `return [];`) that is
no hidden test's expected answer, or `throw new \LogicException('<method> is not implemented yet');`.
Rule constants (targets, holidays, opening hours) are declared in the class. Reference stub class
(head):

```php
<?php
declare(strict_types=1);

namespace Helpdesk;

use DateTimeImmutable;

/** First-response targets (SLAs) by priority. */
final class Sla
{
    public const PRIORITIES = ['urgent', 'high', 'normal'];

    /** Working hours to the first response, by priority. */
    public const TARGET_HOURS = ['urgent' => 1, 'high' => 4, 'normal' => 8];

    /** Public holidays: no SLA clock runs on these days. */
    public const HOLIDAYS = ['2027-01-26', '2027-03-11', '2027-08-15'];

    private const OPEN_HOUR = 9;
    private const CLOSE_HOUR = 18;

    // TODO(HLP-601): when the first response to a ticket of `priority` created at `createdAt` is due.
    // Rules in the question description.
    public function dueAt(DateTimeImmutable $createdAt, string $priority): DateTimeImmutable
    {
        return $createdAt;
    }

    // TODO(HLP-601): whether `ticket` has missed (or is missing) its first-response target at `now`.
    /** @param array<string, mixed> $ticket */
    public function isBreached(array $ticket, DateTimeImmutable $now): bool
    {
        return false;
    }

    // TODO(HLP-601): the breached tickets, most overdue first.
    /**
     * @param list<array<string, mixed>> $tickets
     * @return list<array<string, mixed>>
     */
    public function breached(array $tickets, DateTimeImmutable $now): array
    {
        return [];
    }

    // ... (remaining stubs follow the same shape)
}
```

## Tests (PHPUnit, in process)

Prefer testing the logic classes directly with fixed `DateTimeImmutable` values in `+05:30`; for an
endpoint, build `App::create(new Store(tempnam(...)), $now)` and `->handle()` a request from
`Slim\Psr7\Factory\ServerRequestFactory`. `final class <Feature>Test extends TestCase`, methods
`test<Id><Behaviour>` (`testHlp601UrgentTicketDueOneWorkingHourLater`). Reference sample file:

```php
<?php
declare(strict_types=1);

use Helpdesk\Sla;
use Helpdesk\TicketStore;
use PHPUnit\Framework\TestCase;

/** Sample tests. Times are India time; 2027-01-11 is a Monday. */
final class SlaSampleTest extends TestCase
{
    public function testAnUrgentTicketIsDueAnHourLaterInWorkingHours(): void
    {
        $due = (new Sla())->dueAt(new DateTimeImmutable('2027-01-11T10:00:00+05:30'), 'urgent');
        $this->assertSame('2027-01-11T11:00:00+05:30', $due->format(DATE_ATOM));
    }

    public function testAnUnansweredTicketPastItsTargetIsBreached(): void
    {
        $ticket = ['id' => 1, 'subject' => 'Login fails', 'priority' => 'urgent',
            'created_at' => '2027-01-11T10:00:00+05:30', 'responded_at' => null];
        $this->assertTrue((new Sla())->isBreached($ticket, new DateTimeImmutable('2027-01-11T11:30:00+05:30')));
    }

    public function testTheReportCountsTheTickets(): void
    {
        $path = tempnam(sys_get_temp_dir(), 'tickets') . '.json';
        file_put_contents($path, json_encode([[
            'id' => 1, 'subject' => 'Login fails', 'priority' => 'urgent',
            'created_at' => '2027-01-11T10:00:00+05:30', 'responded_at' => null, 'replies' => 0,
        ]]));
        $report = (new Sla())->report((new TicketStore($path))->all(), new DateTimeImmutable('2027-01-11T10:30:00+05:30'));
        $this->assertSame(1, $report['total']);
    }
}
```

## Platform config (backend)

`framework: PHP`, `environment: php@8.6`, `base: php`, `source: backend`, port 8000.

| | Command |
|---|---|
| build | `composer install` |
| deploy | `php -S 0.0.0.0:8000 -t public` |
| tests | `vendor/bin/phpunit tests --log-junit xunittest-report.xml` |
| sample_tests | `vendor/bin/phpunit sample_tests --log-junit xunittest-report.xml` |
| xmlpath | `xunittest-report.xml` |

(The setter's PHP defaults; the reference's saved config named single files and `junit.xml`.
Directory form runs every `*Test.php` in the folder.)
