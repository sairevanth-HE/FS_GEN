"""Execute generated test suites for A-06 validation.

Runs each part's suites in a throwaway copy of the part dir, against cached
per-stack environments:
- Python backends: uv-managed venv per (python version, requirements.txt hash).
- Node backend / React frontend: node_modules per package.json hash (the
  playbooks fix package.json verbatim, so each stack installs exactly once).

Raises RunnerUnavailable when execution simply isn't possible here (missing
runtime, install/network failure) so the caller can skip validation instead of
failing the question.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

import structlog

from agents.stack_specs import FRONTEND_ONLY_STACKS

logger = structlog.getLogger(__name__)

CACHE_DIR = Path.home() / ".cache" / "fs_gen"
ENV_SETUP_TIMEOUT = 900
SUITE_TIMEOUT = 420
OUTPUT_TAIL = 20000  # jest failure output with DOM dumps is huge; the fixer needs the evidence
JEST_OUTPUT_TAIL = 8000  # jest's DOM dumps repeat the same markup per assertion — smaller cap holds
_ALL_PARTS = frozenset({"backend", "frontend"})

# Frontend stacks whose test files are TypeScript (.tsx) rather than plain JS (.js).
_TS_FRONTEND_STACKS = {"reactts"}

# Frontend stacks that run on Karma/Jasmine (via `ng test`) instead of raw Jest.
_KARMA_FRONTEND_STACKS = {"angular"}
_KARMA_SPEC_FOR_SUITE = {"hidden": "main-test.spec.ts", "sample": "sample-test.spec.ts"}

# Old HackerEarth pins need old interpreters (Flask 1.1/Django 3.x break on 3.12).
_PY_FOR_KIND = {"fastapi": "3.11", "flask": "3.8", "django": "3.8"}

# MySQL creds the Spring Boot playbook's application.properties is fixed to.
_JAVA_DB_HOST = "127.0.0.1"
_JAVA_DB_USER = "root"
_JAVA_DB_PASSWORD = "root"
_JAVA_TEST_CLASS_FOR_SUITE = {"hidden": "mainTest", "sample": "sampleTest"}


class RunnerUnavailable(Exception):
    """Execution not possible in this environment — skip validation, don't fail."""


@dataclass
class SuiteResult:
    suite: str  # e.g. "backend/test.py", "frontend/main.test.js"
    ok: bool
    passed: int
    failed: int
    output: str


def _backend_kind(stack: str) -> str:
    for kind in ("fastapi", "flask", "django", "nodejs"):
        if kind in stack:
            return kind
    if "spring" in stack:  # covers both "spring" and "springboot" — one Maven/JUnit runner for both
        return "java"
    raise ValueError(f"unknown stack: {stack}")


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _sh(cmd: list[str], cwd: Path, timeout: int, env: dict | None = None) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout,
            env={**os.environ, **(env or {})},
        )
    except FileNotFoundError as exc:
        raise RunnerUnavailable(f"missing runtime: {cmd[0]}") from exc


def _timeout_result(name: str) -> SuiteResult:
    """A hung suite is a fixable failure (server never started, un-mocked network
    call), not a pipeline crash — report it so the fixer can act on it."""
    msg = (f"suite TIMED OUT after {SUITE_TIMEOUT}s — the process hung. Typical causes: "
           "the app server is started and never exits, or a test makes a real network call.")
    logger.warning("suite_timeout", suite=name, timeout_s=SUITE_TIMEOUT)
    return SuiteResult(name, False, 0, 0, msg)


def _tail(r: subprocess.CompletedProcess, limit: int = OUTPUT_TAIL) -> str:
    """Head + tail of the run output — parse/import errors print their cause at the TOP."""
    out = r.stdout + "\n" + r.stderr
    if len(out) <= limit:
        return out
    head = limit // 3
    return out[:head] + "\n[... output trimmed ...]\n" + out[-(limit - head):]


# ── Environment caches ──────────────────────────────────────────────────────

def ensure_python_env(requirements: Path, py: str) -> Path:
    """Return the venv python for these pinned requirements, creating it once."""
    env_dir = CACHE_DIR / "venvs" / f"py{py}-{_hash(requirements.read_text())}"
    python = env_dir / "bin" / "python"
    if python.exists():
        return python
    env_dir.parent.mkdir(parents=True, exist_ok=True)
    logger.info("python_env_create", python=py, note="one-time per requirements hash")
    try:
        r = _sh(["uv", "venv", "--python", py, str(env_dir)], cwd=env_dir.parent, timeout=ENV_SETUP_TIMEOUT)
        if r.returncode == 0:
            r = _sh(["uv", "pip", "install", "--python", str(python), "-r", str(requirements)],
                    cwd=requirements.parent, timeout=ENV_SETUP_TIMEOUT)
    except subprocess.TimeoutExpired as exc:
        shutil.rmtree(env_dir, ignore_errors=True)
        raise RunnerUnavailable(f"venv setup timed out for python {py}") from exc
    if r.returncode != 0:
        shutil.rmtree(env_dir, ignore_errors=True)
        raise RunnerUnavailable(f"pip install failed: {_tail(r)[-800:]}")
    return python


def ensure_node_modules(package_json: Path) -> Path:
    """Return a cached node_modules dir for this package.json, installing once."""
    cache = CACHE_DIR / "node" / _hash(package_json.read_text())
    node_modules = cache / "node_modules"
    if node_modules.exists():
        return node_modules
    cache.mkdir(parents=True, exist_ok=True)
    logger.info("npm_install", note="one-time per package.json hash")
    shutil.copy(package_json, cache / "package.json")
    try:
        r = _sh(["npm", "install", "--prefer-offline", "--no-audit", "--no-fund"],
                cwd=cache, timeout=ENV_SETUP_TIMEOUT)
    except subprocess.TimeoutExpired as exc:
        shutil.rmtree(node_modules, ignore_errors=True)
        raise RunnerUnavailable("npm install timed out") from exc
    if r.returncode != 0 or not node_modules.exists():
        shutil.rmtree(node_modules, ignore_errors=True)
        raise RunnerUnavailable(f"npm install failed: {_tail(r)[-800:]}")
    return node_modules


def ensure_maven_repo() -> Path:
    """Shared Maven local-repository cache. Every generated Spring/Spring Boot question uses the
    same fixed pom.xml pins (like every other stack's requirements.txt/package.json), so one repo
    directory — not one per question — serves all of them; -Dmaven.repo.local points here."""
    repo = CACHE_DIR / "maven-repo"
    repo.mkdir(parents=True, exist_ok=True)
    return repo


def _mysql_exec(sql: str) -> None:
    """Run one statement against the local MySQL server the Spring Boot playbook is fixed to
    (root/root@127.0.0.1) — used only to create/drop each run's throwaway database."""
    try:
        r = subprocess.run(
            ["mysql", "-h", _JAVA_DB_HOST, "-u", _JAVA_DB_USER, f"-p{_JAVA_DB_PASSWORD}", "-e", sql],
            capture_output=True, text=True, timeout=30,
        )
    except FileNotFoundError as exc:
        raise RunnerUnavailable("mysql client not installed") from exc
    if r.returncode != 0:
        raise RunnerUnavailable(f"mysql exec failed: {r.stderr[-500:]}")


# ── Output parsers ──────────────────────────────────────────────────────────

def _parse_pytest(out: str) -> tuple[int, int]:
    passed = sum(int(n) for n in re.findall(r"(\d+) passed", out))
    failed = sum(int(n) for n in re.findall(r"(\d+) (?:failed|error)", out))
    return passed, failed


def _parse_jest(out: str) -> tuple[int, int]:
    m = re.search(r"Tests:\s+(?:(\d+) failed, )?(?:(\d+) skipped, )?(?:(\d+) passed, )?(\d+) total", out)
    if not m:
        return 0, 0
    failed = int(m.group(1) or 0)
    passed = int(m.group(3) or 0)
    return passed, failed


def _parse_unittest(out: str) -> tuple[int, int]:
    ran = int(m.group(1)) if (m := re.search(r"Ran (\d+) tests?", out)) else 0
    failed = 0
    if m := re.search(r"FAILED \(([^)]*)\)", out):
        failed = sum(int(n) for n in re.findall(r"(?:failures|errors)=(\d+)", m.group(1)))
    return ran - failed, failed


def _parse_surefire(reports_dir: Path) -> tuple[int, int]:
    """Sum Maven Surefire's real JUnit XML (target/surefire-reports/TEST-*.xml) — unlike jest/
    pytest's regex-parsed stdout, this is structured and doesn't need output scraping."""
    passed = failed = 0
    if not reports_dir.exists():
        return 0, 0
    for f in reports_dir.glob("TEST-*.xml"):
        try:
            root = ET.parse(f).getroot()
        except ET.ParseError:
            continue
        total = int(root.get("tests", 0))
        fail = int(root.get("failures", 0)) + int(root.get("errors", 0))
        passed += total - fail
        failed += fail
    return passed, failed


# ── Suite execution ─────────────────────────────────────────────────────────

def _django_targets(backend: Path) -> dict[str, str]:
    if (backend / "app" / "tests.py").exists():  # Easy layout
        return {"hidden": "app.tests", "sample": "app.sample_tests"}
    return {"hidden": "tests", "sample": "sample_tests"}


def _run_python_backend(kind: str, backend_src: Path, suites: list[str]) -> list[SuiteResult]:
    python = ensure_python_env(backend_src / "requirements.txt", _PY_FOR_KIND[kind])
    results = []
    run_dir = Path(tempfile.mkdtemp(prefix="fsgen-run-"))
    try:
        work = run_dir / "backend"
        shutil.copytree(backend_src, work)
        for suite in suites:
            if kind == "django":
                target = _django_targets(work)["hidden" if suite == "hidden" else "sample"]
                cmd = [str(python), "manage.py", "test", target, "--noinput"]
                name = f"backend/{target}"
            else:
                fname = "test.py" if suite == "hidden" else "sample_test.py"
                cmd = [str(python), "-m", "pytest", fname, "-q", "-p", "no:cacheprovider"]
                name = f"backend/{fname}"
            try:
                r = _sh(cmd, cwd=work, timeout=SUITE_TIMEOUT)
            except subprocess.TimeoutExpired:
                results.append(_timeout_result(name))
                continue
            parse = _parse_unittest if kind == "django" else _parse_pytest
            passed, failed = parse(r.stdout + r.stderr)
            logger.info("suite_result", suite=name, ok=r.returncode == 0, passed=passed, failed=failed)
            results.append(SuiteResult(name, r.returncode == 0, passed, failed, _tail(r)))
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
    return results


def _run_java(backend_src: Path, suites: list[str]) -> list[SuiteResult]:
    """Run Spring/Spring Boot suites via Maven (the project's own ./mvnw when present — Spring
    Boot ships one — else the system `mvn`, which classic Spring's Makefile assumes). Needs a
    JDK + Maven on the host, plus a reachable MySQL server for Spring Boot specifically (classic
    Spring's Hibernate/Mockito playbook never touches a database) — raises RunnerUnavailable if
    either is missing rather than reporting a misleading candidate-code failure.

    Spring Boot's application.properties is fixed to a single db name (hackerearth_db, matching
    what the shipped/running app uses) — running many questions' suites concurrently against that
    same name on one shared MySQL instance would have them stomp on each other's schema (every
    generated app recreates it via ddl-auto=create on boot). So each run gets its own throwaway
    database named after a hash of its own throwaway work dir, created before and dropped after."""
    repo = ensure_maven_repo()
    results = []
    run_dir = Path(tempfile.mkdtemp(prefix="fsgen-run-"))
    db_name = f"fsgen_{_hash(str(run_dir))}"
    db_created = False
    try:
        work = run_dir / "backend"
        shutil.copytree(backend_src, work)
        mvnw = work / "mvnw"
        cmd_base = ["sh", str(mvnw)] if mvnw.exists() else ["mvn"]
        uses_mysql = (work / "src" / "main" / "resources" / "application.properties").exists()
        if uses_mysql:
            _mysql_exec(f"CREATE DATABASE IF NOT EXISTS {db_name}")
            db_created = True
        for suite in suites:
            test_class = _JAVA_TEST_CLASS_FOR_SUITE[suite]
            name = f"backend/{test_class}"
            reports_dir = work / "target" / "surefire-reports"
            shutil.rmtree(reports_dir, ignore_errors=True)
            cmd = [*cmd_base, "test", f"-Dtest={test_class}", f"-Dmaven.repo.local={repo}"]
            if uses_mysql:
                cmd.append(f"-Dspring.datasource.url=jdbc:mysql://{_JAVA_DB_HOST}:3306/{db_name}")
            try:
                r = _sh(cmd, cwd=work, timeout=SUITE_TIMEOUT)
            except subprocess.TimeoutExpired:
                results.append(_timeout_result(name))
                continue
            passed, failed = _parse_surefire(reports_dir)
            logger.info("suite_result", suite=name, ok=r.returncode == 0, passed=passed, failed=failed)
            results.append(SuiteResult(name, r.returncode == 0, passed, failed, _tail(r)))
    finally:
        if db_created:
            try:
                _mysql_exec(f"DROP DATABASE IF EXISTS {db_name}")
            except RunnerUnavailable:
                pass
        shutil.rmtree(run_dir, ignore_errors=True)
    return results


def _run_jest(part_src: Path, part_name: str, files: list[str], extra_args: list[str],
              env: dict | None = None) -> list[SuiteResult]:
    node_modules = ensure_node_modules(part_src / "package.json")
    results = []
    run_dir = Path(tempfile.mkdtemp(prefix="fsgen-run-"))
    try:
        work = run_dir / part_name
        shutil.copytree(part_src, work)
        (work / "node_modules").symlink_to(node_modules)
        jest = str(node_modules / ".bin" / "jest")
        for f in files:
            name = f"{part_name}/{f}"
            try:
                r = _sh([jest, f, "--runInBand", "--forceExit", *extra_args],
                        cwd=work, timeout=SUITE_TIMEOUT, env=env)
            except subprocess.TimeoutExpired:
                results.append(_timeout_result(name))
                continue
            passed, failed = _parse_jest(r.stdout + r.stderr)
            logger.info("suite_result", suite=name, ok=r.returncode == 0, passed=passed, failed=failed)
            results.append(SuiteResult(name, r.returncode == 0, passed, failed, _tail(r, JEST_OUTPUT_TAIL)))
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
    return results


def _parse_karma_junit(junit_path: Path) -> tuple[int, int]:
    """Parse karma-junit-reporter's output: a flat <testsuite tests=".." failures=".." errors=".."
    root (unlike jest-junit's nested <testsuites><testsuite>)."""
    if not junit_path.exists():
        return 0, 0
    try:
        root = ET.parse(junit_path).getroot()
    except ET.ParseError:
        return 0, 0
    total = int(root.get("tests", 0))
    failed = int(root.get("failures", 0)) + int(root.get("errors", 0))
    return total - failed, failed


def _run_karma(part_src: Path, suites: list[str]) -> list[SuiteResult]:
    """Run Angular (karma/jasmine) suites via `ng test --include=<spec>`. Needs a real Chrome
    binary on the host for the ChromeHeadless launcher — raises RunnerUnavailable if it's
    missing rather than reporting a misleading candidate-code failure."""
    node_modules = ensure_node_modules(part_src / "package.json")
    ng = node_modules / ".bin" / "ng"
    if not ng.exists():
        raise RunnerUnavailable("@angular/cli not found in cached node_modules")
    results = []
    run_dir = Path(tempfile.mkdtemp(prefix="fsgen-run-"))
    try:
        work = run_dir / "frontend"
        shutil.copytree(part_src, work)
        (work / "node_modules").symlink_to(node_modules)
        for suite in suites:
            spec = _KARMA_SPEC_FOR_SUITE[suite]
            name = f"frontend/{spec}"
            junit_path = work / "junit.xml"
            junit_path.unlink(missing_ok=True)
            try:
                r = _sh([str(ng), "test", f"--include=**/{spec}", "--watch=false"],
                        cwd=work, timeout=SUITE_TIMEOUT)
            except subprocess.TimeoutExpired:
                results.append(_timeout_result(name))
                continue
            out = r.stdout + r.stderr
            if "No binary for ChromeHeadless" in out or "Unable to find" in out and "Chrome" in out:
                raise RunnerUnavailable(f"Chrome binary not available for headless Angular tests: {_tail(r)[-500:]}")
            passed, failed = _parse_karma_junit(junit_path)
            logger.info("suite_result", suite=name, ok=r.returncode == 0, passed=passed, failed=failed)
            results.append(SuiteResult(name, r.returncode == 0, passed, failed, _tail(r)))
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
    return results


def run_part_suites(stack: str, part_dir: str, suites: list[str] | None = None,
                    parts: set[str] | None = None) -> list[SuiteResult]:
    """Run test suites for one tree (skeleton/ or solution/). suites ⊆ {hidden, sample};
    parts ⊆ {backend, frontend} — narrows which side actually executes, so a validator
    fix round only rerun the part that's still failing instead of re-executing (and
    re-billing) a side that already passed."""
    suites = suites or ["hidden", "sample"]
    parts = parts or _ALL_PARTS
    part = Path(part_dir).resolve()
    results: list[SuiteResult] = []

    if "backend" in parts and stack not in FRONTEND_ONLY_STACKS:
        kind = _backend_kind(stack)
        backend = part / "backend" if (part / "backend").exists() else part
        if kind == "nodejs":
            files = [{"hidden": "tests/index.test.js", "sample": "tests/sample.test.js"}[s] for s in suites]
            results += _run_jest(backend, "backend", files, [], env={"port": "0", "PORT": "0"})
        elif kind == "java":
            results += _run_java(backend, suites)
        else:
            results += _run_python_backend(kind, backend, suites)

    if "frontend" in parts and (part / "frontend").exists():
        if stack in _KARMA_FRONTEND_STACKS:
            results += _run_karma(part / "frontend", suites)
        else:
            ext = "tsx" if stack in _TS_FRONTEND_STACKS else "js"
            files = [{"hidden": f"main.test.{ext}", "sample": f"sample.test.{ext}"}[s] for s in suites]
            results += _run_jest(part / "frontend", "frontend", files, ["--testTimeout=10000"], env={"CI": "true"})
    return results


BOOT_WAIT = 4  # seconds to watch for a startup crash before treating the app as healthy


def boot_check(stack: str, part_dir: str) -> SuiteResult | None:
    """Start the NodeJS app briefly and fail if it crashes on boot.

    The jest suites import the app but a bad startup seed surfaces as an async
    'error' event AFTER the import, so a FK/seed crash slips past them and only
    shows up under `npm start`. This actually runs `node index.js`: if the process
    exits (non-zero) within BOOT_WAIT it crashed; if it is still up, it booted fine.
    Returns a failing SuiteResult on crash, None if it booted or the check is n/a.
    Any environment problem (missing runtime, install failure) → None (skip, don't
    fail the question over infra)."""
    if stack in FRONTEND_ONLY_STACKS or _backend_kind(stack) != "nodejs":
        return None  # frontend-only stacks have no backend; Python stacks import the app in their
        # suites, so a boot crash already fails there
    part = Path(part_dir).resolve()
    backend = part / "backend" if (part / "backend").exists() else part
    try:
        node_modules = ensure_node_modules(backend / "package.json")
    except RunnerUnavailable:
        return None
    run_dir = Path(tempfile.mkdtemp(prefix="fsgen-boot-"))
    try:
        work = run_dir / "backend"
        shutil.copytree(backend, work, ignore=shutil.ignore_patterns("node_modules"))
        (work / "node_modules").symlink_to(node_modules)
        proc = subprocess.Popen(
            ["node", "index.js"], cwd=str(work),
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            env={**os.environ, "port": "0", "PORT": "0"},  # random port — no bind conflicts
        )
        try:
            out = proc.communicate(timeout=BOOT_WAIT)[0]  # returns only if the process EXITS
            logger.warning("boot_crash", stack=stack, exit_code=proc.returncode)
            return SuiteResult("backend/boot", False, 0, 0,
                               f"app crashed on boot (exit {proc.returncode}):\n{_tail_text(out)}")
        except subprocess.TimeoutExpired:
            proc.kill(); proc.communicate()  # still running after BOOT_WAIT => healthy
            logger.info("boot_ok", stack=stack)
            return None
    except FileNotFoundError:
        return None  # node not installed
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)


def _tail_text(out: str) -> str:
    return out if len(out) <= OUTPUT_TAIL else out[-OUTPUT_TAIL:]
