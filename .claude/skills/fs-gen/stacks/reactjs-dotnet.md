# Stack: ReactJS + .NET (ASP.NET Core 10 minimal APIs, in memory)

- Slug: `reactjs-dotnet`
- Format: v2. Read `_shared/v2-project.md` and `_shared/react-vite-frontend.md` first; this file is
  the backend half.
- Reference: setter question 41680 "[ReactJS + .NET] Clinic Booking" (Hard).
- Runtime: .NET 10 SDK (`dotnet@10.0`), C# with nullable and implicit usings. Verified
  2026-12-16 on SDK 10.0.405: a generated Medium question installed, booted and passed every gate. Ship
  `unvalidated` only when the toolchain is missing.
- Statement: "Framework: .NET 10, ASP.NET Core Minimal APIs", "Testing Framework: xUnit",
  "Data Storage: In-memory storage using `backend/Schedule.cs`". README stack line:
  ".NET 10 · ASP.NET Core minimal APIs · xUnit".

## Backend file structure (ONE project: the API and its tests)

```
backend/
  <Project>.csproj        # verbatim except RootNamespace; IsTestProject + GenerateProgramFile=false
  Program.cs              # top-level `<Api>.Build(args).Run();` + static class <Api> { Build(...) }
  <Store>.cs              # in-memory store (Schedule): seeded, DI singleton, reads TimeProvider
  <Logic>.cs              # static class with the stubbed ticket methods (Slots.cs)
  TestApp.cs              # in-memory TestServer + FakeTimeProvider for the tests; complete
  tests/<Feature>Tests.cs           # hidden: [Trait("Category", "Hidden")]
  sample_tests/<Feature>SampleTests.cs  # sample: [Trait("Category", "Sample")]
```

One project means `dotnet run` and `dotnet test` both work from `backend/`; the two suites are told
apart only by the xUnit trait, so EVERY test class carries its trait (a sample class without
`Category=Sample` silently drops out of the sample run).

## `<Project>.csproj` (verbatim; change only `RootNamespace` and the file name)

```xml
<Project Sdk="Microsoft.NET.Sdk.Web">

  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <RootNamespace>ClinicBooking</RootNamespace>
    <!-- The API and its tests are one project, so `dotnet test` and `dotnet run` both work from
         this folder. Tests are told apart by category: Sample (sample_tests/) and Hidden (tests/). -->
    <IsTestProject>true</IsTestProject>
    <GenerateProgramFile>false</GenerateProgramFile>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="Microsoft.AspNetCore.TestHost" Version="10.0.15" />
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="18.12.0" />
    <PackageReference Include="xunit" Version="2.9.3" />
    <PackageReference Include="xunit.runner.visualstudio" Version="3.1.5" />
    <PackageReference Include="JunitXml.TestLogger" Version="8.1.0" />
    <PackageReference Include="Microsoft.Extensions.TimeProvider.Testing" Version="10.11.1" />
  </ItemGroup>

</Project>
```

## Infrastructure (patterns)

`Program.cs`: a `Build(string[] args, TimeProvider? clock = null, Action<WebApplicationBuilder>?
configure = null)` factory that registers the clock and store as singletons, sets snake_case JSON
(`JsonNamingPolicy.SnakeCaseLower`), maps every route with `Results.NotFound(new { error = ... })`
/ `Results.Conflict` / `Results.BadRequest` / `Results.Created`, and `ContentRootPath =
AppContext.BaseDirectory` (so the test host finds its root):

```csharp
// Clinic Booking API (ASP.NET Core minimal APIs). `dotnet run --urls http://0.0.0.0:8000`.
using ClinicBooking;

ClinicApi.Build(args).Run();

namespace ClinicBooking
{
    public static class ClinicApi
    {
        /// <summary>The app. Tests pass a fixed clock and an in-memory server (TestServer).</summary>
        public static WebApplication Build(string[] args, TimeProvider? clock = null, Action<WebApplicationBuilder>? configure = null)
        {
            var builder = WebApplication.CreateBuilder(new WebApplicationOptions
            {
                Args = args,
                ContentRootPath = AppContext.BaseDirectory,
            });
            builder.Services.AddSingleton(clock ?? TimeProvider.System);
            builder.Services.AddSingleton<Schedule>();
            builder.Services.ConfigureHttpJsonOptions(o =>
                o.SerializerOptions.PropertyNamingPolicy = System.Text.Json.JsonNamingPolicy.SnakeCaseLower);
            configure?.Invoke(builder);

            var app = builder.Build();

            app.MapGet("/api/health", () => new { status = "ok" });

            app.MapGet("/api/doctors", (Schedule schedule) => schedule.Doctors);

            app.MapGet("/api/doctors/{doctorId}/slots", (string doctorId, DateOnly date, Schedule schedule) =>
                schedule.FindDoctor(doctorId) is null
                    ? Results.NotFound(new { error = "doctor not found" })
                    : Results.Ok(schedule.FreeSlots(doctorId, date)));

            app.MapGet("/api/doctors/{doctorId}/day", (string doctorId, DateOnly date, Schedule schedule) =>
                schedule.FindDoctor(doctorId) is null
                    ? Results.NotFound(new { error = "doctor not found" })
                    : Results.Ok(schedule.Day(doctorId, date)));

            app.MapPost("/api/appointments", (BookingRequest request, Schedule schedule) =>
            {
                if (request.RepeatWeeks > 0)
                {
                    var (series, seriesError) = schedule.BookSeries(request);
                    return seriesError switch
                    {
                        null => Results.Created("/api/appointments", series),
                        BookingError.DoctorNotFound => Results.NotFound(new { error = "doctor not found" }),
                        BookingError.SlotTaken => Results.Conflict(new { error = "that slot is already booked" }),
                        _ => Results.BadRequest(new { error = "not a bookable slot" }),
                    };
                }
                var (appointment, error) = schedule.Book(request);
                return error switch
                {
                    null => Results.Created($"/api/appointments/{appointment!.Id}", appointment),
                    BookingError.DoctorNotFound => Results.NotFound(new { error = "doctor not found" }),
                    BookingError.SlotTaken => Results.Conflict(new { error = "that slot is already booked" }),
                    _ => Results.BadRequest(new { error = "not a bookable slot" }),
                };
            });

            app.MapDelete("/api/appointments/{id:int}", (int id, Schedule schedule) =>
                schedule.Cancel(id)
                    ? Results.NoContent()
                    : Results.NotFound(new { error = "appointment not found" }));

            app.MapDelete("/api/series/{seriesId}", (string seriesId, Schedule schedule) =>
            {
                var cancelled = schedule.CancelSeriesFrom(seriesId, schedule.Now);
                return cancelled > 0
                    ? Results.Ok(new { cancelled })
                    : Results.NotFound(new { error = "series not found" });
            });

            return app;
        }
    }
}
```

`TestApp.cs` (keep its shape; change the fixed date and the store property):

```csharp
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.Time.Testing;

namespace ClinicBooking;

/// <summary>
/// The API on an in-memory server with "now" fixed in India time, for the tests (sample and
/// hidden). Don't change this file: the tests depend on it.
/// </summary>
public sealed class TestApp : IAsyncDisposable
{
    private readonly WebApplication _app;

    public HttpClient Client { get; }
    public Schedule Schedule { get; }

    private TestApp(WebApplication app)
    {
        _app = app;
        Client = app.GetTestClient();
        Schedule = app.Services.GetRequiredService<Schedule>();
    }

    /// <summary>The API at 2027-01-11 hour:minute IST.</summary>
    public static async Task<TestApp> StartAsync(int hour = 8, int minute = 0)
    {
        // FakeTimeProvider keeps the instant as UTC (it drops the offset), so convert IST first.
        var ist = new DateTimeOffset(2027, 1, 11, hour, minute, 0, TimeSpan.FromHours(5.5));
        var clock = new FakeTimeProvider(ist.ToUniversalTime());
        clock.SetLocalTimeZone(TimeZoneInfo.FindSystemTimeZoneById("Asia/Kolkata"));
        var app = ClinicApi.Build([], clock, b => b.WebHost.UseTestServer());
        await app.StartAsync();
        return new TestApp(app);
    }

    public async ValueTask DisposeAsync()
    {
        Client.Dispose();
        await _app.DisposeAsync();
    }
}
```

## Stub convention

A static method with its final signature, `// TODO(<ID>): <one line>. Rules in the question
description.` above it, and `throw new NotImplementedException("<Class>.<Method> is not implemented
yet");` (a 500 when served; under TestServer the exception is raised straight into the test, so every
hidden test fails). Planted bugs sit in finished
helpers next to the stubs (the reference's `IsBookable` uses `time <= doctor.ClosesAt`, booking a
slot that starts at closing time). Reference:

```csharp
namespace ClinicBooking;

public static class Slots
{
    // TODO(CLN-501): the free 30-minute slots of `doctor` on `date`. Rules in the question description.
    public static List<DateTime> Free(Doctor doctor, DateOnly date, IReadOnlyList<Appointment> booked, DateTime now)
    {
        throw new NotImplementedException("Slots.Free is not implemented yet");
    }

    // TODO(CLN-502): the dates a weekly series would fall on. Rules in the question description.
    public static List<DateTime> SeriesDates(DateTime first, int weeks)
    {
        throw new NotImplementedException("Slots.SeriesDates is not implemented yet");
    }

    // TODO(CLN-503): the day's summary for GET /api/doctors/{id}/day. Rules in the question description.
    public static DaySummary Summarise(Doctor doctor, DateOnly date, IReadOnlyList<Appointment> booked, DateTime now)
    {
        throw new NotImplementedException("Slots.Summarise is not implemented yet");
    }

    // A slot can be booked when it is one of the doctor's slots and is not in the past.
    public static bool IsBookable(Doctor doctor, DateTime startsAt, DateTime now)
    {
        var time = TimeOnly.FromDateTime(startsAt);
        var minutesIn = (time - doctor.OpensAt).TotalMinutes;
        return time >= doctor.OpensAt
            && time <= doctor.ClosesAt
            && minutesIn % Schedule.SlotLength.TotalMinutes == 0
            && startsAt > now;
    }
}
```

## Tests (xUnit + TestServer, in process)

`await using var app = await TestApp.StartAsync(hour, minute);` per test, then
`app.Client.GetFromJsonAsync<T>` / `PostAsJsonAsync`, `Assert.Equal(HttpStatusCode.Created, ...)`.
Hidden method names `<Id>_<Behaviour>` (`Cln501_LastSlotStartsHalfAnHourBeforeClosing`). Reference
sample file:

```csharp
using System.Net;
using System.Net.Http.Json;
using Xunit;

namespace ClinicBooking.SampleTests;

/// <summary>Sample tests (category Sample). "Now" is Monday 2027-01-11, 08:00 IST.</summary>
[Trait("Category", "Sample")]
public class BookingSampleTests
{
    [Fact]
    public async Task ListsTheFirstFreeSlotOfTheDay()
    {
        await using var app = await TestApp.StartAsync();
        var slots = await app.Client.GetFromJsonAsync<List<DateTime>>("/api/doctors/d1/slots?date=2027-01-11");
        Assert.Equal(new DateTime(2027, 1, 11, 9, 0, 0), slots![0]);
    }

    [Fact]
    public async Task BooksAFreeSlot()
    {
        await using var app = await TestApp.StartAsync();
        var response = await app.Client.PostAsJsonAsync("/api/appointments",
            new { doctor_id = "d1", patient = "Asha", starts_at = "2027-01-11T09:30:00" });
        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        var slots = await app.Client.GetFromJsonAsync<List<DateTime>>("/api/doctors/d1/slots?date=2027-01-11");
        Assert.DoesNotContain(new DateTime(2027, 1, 11, 9, 30, 0), slots!);
    }

    [Fact]
    public async Task ReportsTheDayAtAGlance()
    {
        await using var app = await TestApp.StartAsync();
        var response = await app.Client.GetAsync("/api/doctors/d1/day?date=2027-01-12");
        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        Assert.Contains("\"total\"", await response.Content.ReadAsStringAsync());
    }
}
```

## Platform config (backend)

`framework: .NET`, `environment: dotnet@10.0`, `base: dotnet`, `source: backend`, port 8000.

| | Command |
|---|---|
| build | `dotnet restore` |
| deploy | `dotnet run --urls http://0.0.0.0:8000` |
| tests | `dotnet test --filter Category=Hidden --logger "junit;LogFilePath=xunittest-report.xml"` |
| sample_tests | `dotnet test --filter Category=Sample --logger "junit;LogFilePath=xunittest-report.xml"` |
| xmlpath | `xunittest-report.xml` |

The setter default and the reference run the hidden command WITHOUT a filter (`dotnet test --logger
...`), which runs the sample tests too and adds them to the score. Use `--filter Category=Hidden`
so the hidden run counts exactly the hidden suite (SKILL.md stage 6c).
