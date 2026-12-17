# Stack: ReactJS + Go (standard library, in memory)

- Slug: `reactjs-go`
- Format: v2. Read `_shared/v2-project.md` and `_shared/react-vite-frontend.md` first; this file is
  the backend half.
- Reference: setter question 41679 "[ReactJS + Go] Link Shortener" (Hard).
- Runtime: Go 1.27 (`golang@1.27`), standard library only: Go 1.22+ `http.ServeMux` method
  patterns (`"GET /api/links"`, `r.PathValue("code")`), `encoding/json`, `net/http/httptest`. No
  third-party module, so `go.mod` has no `require` and there is no `go.sum`. The platform provides
  `go-junit-report` on the PATH. Verified
  2026-12-16 on Go 1.27.5: a generated Medium question installed, booted and passed every gate. Ship
  `unvalidated` only when the toolchain is missing.
- Statement: "Language: Go 1.27", "Framework: net/http (standard library)",
  "Data Storage: In-memory storage using `backend/<pkg>/store.go`". README stack line:
  "Go 1.27 · net/http (standard library)".

## Backend file structure

```
backend/
  go.mod                  # module <project-without-dashes>, go 1.27
  main.go                 # flag -port (default 8000), ListenAndServe on 0.0.0.0; complete
  <pkg>/                  # one package named after the domain (shortener)
    server.go             # NewServer(store) http.Handler: every route, writeJSON helper; complete
    store.go              # Store: NewStore() (empty), a mutex, Now() and SetClock(func() time.Time)
    <logic>.go            # the stubbed ticket functions (codes.go)
  tests/<feature>_test.go          # hidden: package tests
  sample_tests/<feature>_test.go   # sample: package sample_tests
```

Test folders hold only `_test.go` files in their own package and import the domain package
(`"<module>/<pkg>"`), so they use the exported API only. Anything a test must control (the clock)
goes through an exported method (`store.SetClock(func() time.Time { ... })`).
The reference starts empty; when seed rows are wanted, seed them in `main.go` through exported store
methods, so tests still start from an empty `NewStore()`.

## Verbatim shape files

`go.mod` (change only the module name):

```go
module linkshortener

go 1.27
```

`main.go` (change only the import path, the package name, the log line and any seeding call):

```go
// Link Shortener API. `go run . -port 8000` serves it on http://0.0.0.0:8000.
package main

import (
	"flag"
	"fmt"
	"log"
	"net/http"

	"linkshortener/shortener"
)

func main() {
	port := flag.Int("port", 8000, "port to listen on")
	flag.Parse()
	addr := fmt.Sprintf("0.0.0.0:%d", *port)
	log.Printf("Link Shortener API on http://%s", addr)
	log.Fatal(http.ListenAndServe(addr, shortener.NewServer(shortener.NewStore())))
}
```

## Stub convention

`// TODO(<ID>): <one line>. Rules in the question description.` above the function, the body a
bare zero-value return. Zero values must not be a correct answer for any hidden test (an empty
code, `0`, `false`, an empty struct): when one would be, the hidden tests must pin a non-zero case
for that function first. Reference:

```go
package shortener

// Alphabet of short codes: digits, then lower case, then upper case (base 62).
const Alphabet = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

// MinCodeLength: short codes are at least this long, so early links don't look like "1".
const MinCodeLength = 4

// Reserved codes never handed out: they collide with the site's own paths, or read badly.
var Reserved = map[string]bool{"api": true, "admin": true, "help": true, "root": true}

// TODO(LNK-401): the short code of link id n (n >= 1). Rules in the question description.
func EncodeID(n int) string {
	return ""
}

// TODO(LNK-401): the link id of a short code, or 0 if code is not a valid code.
func DecodeID(code string) int {
	return 0
}

// TODO(LNK-402): true if code is acceptable as a custom code. Rules in the question description.
func ValidCustomCode(code string) bool {
	return false
}
```

## Tests (`testing` + `httptest`, in process)

`server := httptest.NewServer(<pkg>.NewServer(<pkg>.NewStore())); defer server.Close()` per test,
plain `http.Get`/`http.Post`, `t.Fatalf` with the got/want values. Hidden test names
`Test<ID-without-dash><Behaviour>` (`TestLNK401EncodesSequentialIDs`). Reference sample file:

```go
package sample_tests

import (
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"linkshortener/shortener"
)

func TestCreatesAShortLinkAndRedirects(t *testing.T) {
	server := httptest.NewServer(shortener.NewServer(shortener.NewStore()))
	defer server.Close()

	resp, err := http.Post(server.URL+"/api/links", "application/json", strings.NewReader(`{"url":"https://go.dev/doc/"}`))
	if err != nil || resp.StatusCode != http.StatusCreated {
		t.Fatalf("create: %v %v", err, resp.Status)
	}

	client := &http.Client{CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
	redirect, err := client.Get(server.URL + "/r/0001")
	if err != nil {
		t.Fatal(err)
	}
	if redirect.StatusCode != http.StatusFound || redirect.Header.Get("Location") != "https://go.dev/doc/" {
		t.Fatalf("got %v to %q", redirect.Status, redirect.Header.Get("Location"))
	}
}

func TestEncodesTheFirstIDs(t *testing.T) {
	if got := shortener.EncodeID(1); got != "0001" {
		t.Fatalf("EncodeID(1) = %q, want 0001", got)
	}
}

func TestStatsCountTheLinks(t *testing.T) {
	store := shortener.NewStore()
	store.Add("alpha", "https://a.example/")
	if got := store.Stats().Links; got != 1 {
		t.Fatalf("Stats().Links = %d, want 1", got)
	}
}
```

## Platform config (backend)

`framework: Go`, `environment: golang@1.27`, `base: golang`, `source: backend`, port 8000.

| | Command |
|---|---|
| build | `go mod download` |
| deploy | `go run . -port 8000` |
| tests | `go test ./tests/... -v 2>&1 \| go-junit-report > xunittest-report.xml` |
| sample_tests | `go test ./sample_tests/... -v 2>&1 \| go-junit-report > xunittest-report.xml` |
| xmlpath | `xunittest-report.xml` |

(The setter's Go defaults. The reference's saved config used `go build ./...` and
`go test -v -count=1 ... > xunitreport.xml`; both work. Keep `-count=1` if you add it, so a cached
result never hides a change.) Boot smoke: `go build ./... && go vet ./...` on both trees.
