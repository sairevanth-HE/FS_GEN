# Stack: ReactJS + Spring Boot (Spring Boot 4, Java 25, in memory)

- Slug: `reactjs-springboot` (rewritten 2026-12-16 for platform v2; the v1 version paired the
  webpack frontend with a JPA/H2 backend; retired)
- Format: v2. Read `_shared/v2-project.md` and `_shared/react-vite-frontend.md` first; this file is
  the backend half.
- Reference: setter question 41678 "[ReactJS + Spring Boot] Library Loans" (Hard).
- Runtime: Java 25 (`java@25`), Maven, Spring Boot 4.2 (note the Boot 4 starter names:
  `spring-boot-starter-webmvc`, `spring-boot-starter-webmvc-test`, and the test annotation package
  `org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc`). Verified
  2026-12-16 on JDK 25.0.5 and Maven 3.8.7: a generated Medium question installed, booted and passed every gate. Ship
  `unvalidated` only when the toolchain is missing.
  Never lower `java.version` to make it build.
- Statement: "Language: Java 25", "Framework: Spring Boot 4", "Data Storage: In-memory storage using
  `backend/src/main/java/com/example/<pkg>/<Store>.java`". README stack line:
  "Java 25 · Spring Boot 4 · Maven".

## Backend file structure

```
backend/
  pom.xml                                    # verbatim except artifactId/name
  src/main/resources/application.properties  # port 8000 on 0.0.0.0
  src/main/java/com/example/<pkg>/
    <App>Application.java    # @SpringBootApplication main
    ClockConfig.java         # Clock bean in Asia/Kolkata (tests replace it)
    <Store>.java             # @Component in-memory store (records + seeded lists); complete
    <Controller>.java        # @RestController under /api, records for request/response; complete
    <Logic>.java             # @Component per ticket group with the stubbed methods (Fines, Loans)
  src/test/java/tests/<Feature>Test.java                 # hidden: package tests
  src/test/java/sample_tests/<Feature>SampleTest.java    # sample: package sample_tests
```

## Verbatim files

`pom.xml` (change only `artifactId` and `name`; no JPA, no database, no Lombok):

```xml
<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 https://maven.apache.org/xsd/maven-4.0.0.xsd">
  <modelVersion>4.0.0</modelVersion>

  <parent>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-parent</artifactId>
    <version>4.2.0</version>
    <relativePath/>
  </parent>

  <groupId>com.example</groupId>
  <artifactId>library-loans</artifactId>
  <version>1.0.0</version>
  <name>Library Loans API</name>

  <properties>
    <java.version>25</java.version>
  </properties>

  <dependencies>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-webmvc</artifactId>
    </dependency>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-validation</artifactId>
    </dependency>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-webmvc-test</artifactId>
      <scope>test</scope>
    </dependency>
  </dependencies>

  <build>
    <plugins>
      <plugin>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-maven-plugin</artifactId>
      </plugin>
    </plugins>
  </build>
</project>
```

```properties
spring.application.name=library-loans
server.port=8000
server.address=0.0.0.0
```

```java
package com.example.library;

import java.time.Clock;
import java.time.ZoneId;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/** The library's clock: Indian time. Tests replace it with a fixed clock. */
@Configuration
public class ClockConfig {
    @Bean
    public Clock clock() {
        return Clock.system(ZoneId.of("Asia/Kolkata"));
    }
}
```

## Stub convention

Business logic sits in `@Component` classes the controller already calls. Each stubbed method keeps
its final signature, has `// TODO(<ID>): <one line>. Rules in the question description.`
above it and `throw new UnsupportedOperationException("<method> is not implemented yet");` as the
body. Constants the rules use (rates, caps, bands) are declared, documented and final in the same
class. Outcomes the controller maps to statuses are sealed result types (`Result.Ok` /
`Result.Refused(reason)` → 409 `{"error": reason}`). Reference:

```java
package com.example.library;

import com.example.library.Library.Loan;
import java.util.List;
import org.springframework.stereotype.Component;

/** Late-return fines. */
@Component
public class Fines {

    /** Rupees per day for the first week late. */
    public static final int FINE_PER_DAY = 10;
    /** Rupees per day from the eighth day late onwards. */
    public static final int FINE_PER_DAY_AFTER_A_WEEK = 25;
    /** Days charged at the lower rate before the higher one starts. */
    public static final int GRACE_BAND = 7;
    /** The most one loan can be fined, in rupees. */
    public static final int MAX_FINE = 300;

    /** A late loan as GET /api/loans/overdue lists it. */
    public record Overdue(long loanId, String isbn, String member, String dueOn, long daysLate, int fine) {}

    /** What one member owes, as GET /api/members/{member}/dues reports it. */
    public record Dues(String member, int openLoans, int overdueLoans, int totalFine, boolean canBorrow) {}

    private final Library library;

    public Fines(Library library) {
        this.library = library;
    }

    // TODO(LIB-301): the fine for `loan`, in rupees. The rules are in the question description.
    public int fineFor(Loan loan) {
        throw new UnsupportedOperationException("fineFor is not implemented yet");
    }

    // TODO(LIB-301): the late loans still out, for GET /api/loans/overdue.
    public List<Overdue> overdue(List<Loan> loans) {
        throw new UnsupportedOperationException("overdue is not implemented yet");
    }

    // TODO(LIB-303): what one member owes, for GET /api/members/{member}/dues.
    public Dues duesFor(String member) {
        throw new UnsupportedOperationException("duesFor is not implemented yet");
    }
}
```

## Tests (JUnit 5 + MockMvc, full context, fixed clock)

`@SpringBootTest(classes = {<App>Application.class, <Test>.FixedClock.class})`,
`@AutoConfigureMockMvc`, `@DirtiesContext(classMode = AFTER_EACH_TEST_METHOD)` (fresh store per
test), a nested `@TestConfiguration` with a `@Primary Clock` fixed in Asia/Kolkata, then
`mvc.perform(...).andExpect(status()...).andExpect(jsonPath(...))`. Pure `@Component` logic may also
be unit-tested with `new`. Hidden method names `<id><Behaviour>` (`lib301FineCapsAtThreeHundred`).
Reference sample file:

```java
package sample_tests;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.example.library.LibraryApplication;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneId;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Primary;
import org.springframework.http.MediaType;
import org.springframework.test.annotation.DirtiesContext;
import org.springframework.test.web.servlet.MockMvc;

/** Sample tests: the API end to end, with "now" fixed at 2027-01-10 11:30 IST. */
@SpringBootTest(classes = {LibraryApplication.class, LoansSampleTest.FixedClock.class})
@AutoConfigureMockMvc
@DirtiesContext(classMode = DirtiesContext.ClassMode.AFTER_EACH_TEST_METHOD)
class LoansSampleTest {

    @TestConfiguration
    static class FixedClock {
        @Bean
        @Primary
        Clock fixedClock() {
            return Clock.fixed(Instant.parse("2027-01-10T06:00:00Z"), ZoneId.of("Asia/Kolkata"));
        }
    }

    @Autowired
    MockMvc mvc;

    @Test
    void borrowingABookMakesItUnavailable() throws Exception {
        mvc.perform(post("/api/loans").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"isbn\":\"9780135957059\",\"member\":\"Asha\"}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.dueOn").value("2027-01-24"));
        mvc.perform(get("/api/books")).andExpect(jsonPath("$[0].available").value(false));
    }

    @Test
    void returningOnTimeHasNoFine() throws Exception {
        mvc.perform(post("/api/loans").contentType(MediaType.APPLICATION_JSON)
                .content("{\"isbn\":\"9780135957059\",\"member\":\"Asha\"}"));
        mvc.perform(post("/api/loans/1/return"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.fine").value(0));
    }

    @Test
    void aFreshMemberOwesNothing() throws Exception {
        mvc.perform(get("/api/members/Asha/dues"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.openLoans").value(0))
                .andExpect(jsonPath("$.canBorrow").value(true));
    }

    @Test
    void renewingPushesTheDueDateOut() throws Exception {
        mvc.perform(post("/api/loans").contentType(MediaType.APPLICATION_JSON)
                .content("{\"isbn\":\"9780135957059\",\"member\":\"Asha\"}"));
        mvc.perform(post("/api/loans/1/renew"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.dueOn").value("2027-02-07"));
    }
}
```

## Platform config (backend)

`framework: SpringBoot`, `environment: java@25`, `base: java`, `source: backend`, port 8000. Taken
from the reference's saved (validated) config, with the class names generalised:

| | Commands |
|---|---|
| build | `mvn clean install -DskipTests`, `mvn clean` |
| deploy | `mvn spring-boot:run` |
| tests | `mvn clean test -Dtest=<Feature>Test`, `junit-merge -o xunitreport.xml -d target/surefire-reports/` |
| sample_tests | `mvn clean test -Dtest=<Feature>SampleTest`, `junit-merge -o xunitreport.xml -d target/surefire-reports/` |
| xmlpath | `xunitreport.xml` |

Use exactly one hidden class and one sample class, so `-Dtest=<Class>` selects each suite exactly
(the setter's prefilled `-Dtest='tests.**'` / `'sample_tests.**'` forms also select each suite
exactly, verified 2026-12-16). `clean` is required and differs from the reference: Surefire keeps old
reports, so without it a run merges the previous suite's results into `xunitreport.xml`. `junit-merge` is
provided by the platform.
