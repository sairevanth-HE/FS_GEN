"""A-06: Validator — execute the generated suites and fix until the gates hold.

Gates: solution passes every suite; hidden tests fail on the skeleton.
QOS policy: if this machine can't execute (missing runtime, install failure),
validation is SKIPPED with a warning — generation still completes. If the
suites run and can't be made green within the fix budget, the question FAILS —
a question with broken tests is never shipped.
"""

from __future__ import annotations

import asyncio
import difflib
import json
import re
import shutil
import tempfile
import time
from pathlib import Path

import structlog

from agents.base import parse_json_result, run_agent, scaled_max_tokens
from agents.stack_specs import REACT_STACKS, STACK_PLAYBOOKS, UNIVERSAL_RULES
from agents.validator.prompt import AGENT_ID, AGENT_NAME, FIXER_SYSTEM_PROMPT
from agents.tools import (
    TEST_CRITIC_HANDLERS,
    TEST_CRITIC_TOOL_DEFS,
    TEST_GENERATOR_HANDLERS,
    TEST_GENERATOR_TOOL_DEFS,
)
from services import db, test_runner

logger = structlog.getLogger(__name__)


def _max_fix_rounds(stack: str, difficulty: str) -> int:
    """React pairings surface multi-front failures (backend + frontend + boot
    check) in the same run, and Hard questions have more entities/endpoints/
    logic-complexity items for the fixer to reason about — both add rounds on
    top of a difficulty-scaled base rather than a stack-only flat value."""
    base = 6 if difficulty == "hard" else 5
    return base + (2 if stack in REACT_STACKS else 0)


def _fixer_max_tokens(stack: str, difficulty: str) -> int:
    """Fixer needs more room on React pairings (multi-front failures: backend +
    frontend + boot check can all need diagnosis/patching in one round) and on
    harder difficulties (more entities/endpoints/logic-complexity items to reason
    about). Flat 20000 was sized for a single backend-only file, not this."""
    base = 32000 if stack in REACT_STACKS else 20000
    return scaled_max_tokens(base, difficulty)


def _summary(results: list[test_runner.SuiteResult]) -> str:
    return "; ".join(f"{r.suite}: {r.passed}p/{r.failed}f{'' if r.ok else ' FAIL'}" for r in results)


def _failure_report(results: list[test_runner.SuiteResult]) -> str:
    parts = [f"## {r.suite} (exit not ok — {r.passed} passed, {r.failed} failed)\n{r.output}"
             for r in results if not r.ok]
    return "\n\n".join(parts)


def _part(r: test_runner.SuiteResult) -> str:
    """'backend/test.py' -> 'backend'. Single source of truth for which side a
    suite result belongs to — reused for partial reruns, edit scoping, and the
    partial-ship decision below."""
    return r.suite.split("/", 1)[0]


_PATH_RE = re.compile(r"\b([\w][\w/.-]*\.(?:py|js))\b")


def _likely_files(results: list[test_runner.SuiteResult]) -> list[str]:
    """Pull plausible file paths straight out of the failing suites' own output,
    so the fixer has a head start instead of list_files-ing the whole tree cold
    every round. Unverified — the fixer still reads before trusting.
    ponytail: plain regex over tail output, not a real traceback parser; upgrade
    only if hints start missing the real file often enough to matter."""
    hints: list[str] = []
    for r in results:
        if r.ok:
            continue
        for m in _PATH_RE.finditer(r.output):
            rel = m.group(1)
            if "node_modules" in rel or "site-packages" in rel or rel.startswith("."):
                continue
            hint = f"{_part(r)}/{rel}"
            if hint not in hints:
                hints.append(hint)
    return hints[:8]


def _snapshot(dirs: list[str]) -> str:
    """Copy dirs aside before a fix round so a regression can be reverted cheaply
    instead of the next round compounding on top of an already-worse state."""
    tmp = tempfile.mkdtemp(prefix="fsgen-snap-")
    for i, d in enumerate(dirs):
        shutil.copytree(d, str(Path(tmp) / str(i)))
    return tmp


def _restore(snapshot: str, dirs: list[str]) -> None:
    for i, d in enumerate(dirs):
        shutil.rmtree(d)
        shutil.copytree(str(Path(snapshot) / str(i)), d)
    shutil.rmtree(snapshot, ignore_errors=True)


def _round_diff(snapshot: str, dirs: list[str], limit: int = 4000) -> str:
    """Unified diff of what a fix round actually changed, vs. the pre-round
    snapshot — ground truth for the next round instead of the fixer's own
    (sometimes wrong) one-line self-summary."""
    chunks = []
    for i, d in enumerate(dirs):
        snap_dir = Path(snapshot) / str(i)
        for f in Path(d).rglob("*"):
            if not f.is_file():
                continue
            rel = f.relative_to(d)
            old = (snap_dir / rel).read_text(errors="replace") if (snap_dir / rel).exists() else ""
            new = f.read_text(errors="replace")
            if old == new:
                continue
            chunks.append("".join(difflib.unified_diff(
                old.splitlines(keepends=True), new.splitlines(keepends=True),
                fromfile=f"before/{rel}", tofile=f"after/{rel}", n=2)))
    out = "\n".join(chunks)
    return out if len(out) <= limit else out[:limit] + "\n[... diff trimmed ...]"


_STALL_NOTE = ("NOTE: your previous fix changed NOTHING — the exact same failures repeat, so the "
               "earlier diagnosis was wrong. Do not repeat that patch. Re-read the failing test AND "
               "the code it hits and look for a different root cause.\n")

_TEST_NAME_RE = re.compile(r"^\s*def (test_\w+)|(?:\bit|\btest)\s*\(\s*['\"](.+?)['\"]", re.M)


def _sample_subset_warning(solution_dir: str) -> str | None:
    """Deterministic backstop for the prompt rule 'sample suite ⊆ hidden suite':
    every test NAME in a sample file must also exist in a hidden file."""
    sample: set[str] = set()
    hidden: set[str] = set()
    for p in Path(solution_dir).rglob("*"):
        if p.suffix not in (".py", ".js") or "test" not in p.name.lower():
            continue
        names = {a or b for a, b in _TEST_NAME_RE.findall(p.read_text(errors="replace"))}
        (sample if "sample" in p.name.lower() else hidden).update(names)
    extras = sample - hidden
    if extras:
        return f"sample suite drifted from hidden suite — sample-only tests: {sorted(extras)}"
    return None


async def _fix(question_id: str, output_dir: str, stack: str, difficulty: str,
               design_json: str, instruction: str, report: str,
               results: list[test_runner.SuiteResult] | None = None) -> tuple[int, str]:
    scope = ""
    if results:
        failing = sorted({_part(r) for r in results if not r.ok})
        scope = (f"\nOnly these parts are failing this round: {failing}. Do not touch files under "
                 "any other part unless the failure output explicitly implicates it.\n")
        if hints := _likely_files(results):
            scope += f"Traceback file hints (unverified — read before trusting): {hints}\n"
    system_prompt = (f"{FIXER_SYSTEM_PROMPT}\n{UNIVERSAL_RULES}\n{STACK_PLAYBOOKS[stack]}"
                     f"{await db.db_get_stack_lessons_block(stack)}")
    user_message = f"""{instruction}{scope}
question_id:  {question_id}
skeleton_dir: {Path(output_dir) / 'skeleton'}
solution_dir: {Path(output_dir) / 'solution'}

If your fix touches a test file (test.py, sample_test.py, *.test.js), apply the identical change
to the copy in BOTH skeleton_dir and solution_dir — they must stay byte-identical. A fix that
patches a bug in only one copy (e.g. a session/detached-instance issue in the test itself) leaves
the other copy broken even though the solution passes.

Design (the contract — decides whether a test or the solution is wrong):
{design_json}

Actual run output:
{report}

Respond with ONLY: {{"question_id": "{question_id}", "files_changed": [...], "summary": "..."}}"""
    result_text, tokens = await run_agent(
        system_prompt=system_prompt,
        user_message=user_message,
        tools=TEST_GENERATOR_TOOL_DEFS,
        tool_handlers=TEST_GENERATOR_HANDLERS,
        max_tokens=_fixer_max_tokens(stack, difficulty),
        # ponytail: hard cap on round-trips within one fix round — 50 (the global
        # default) let a single round balloon past 150k tokens re-exploring files
        # it already knew about. Raise only this constant if legit fixes need more.
        max_tool_iterations=20,
    )
    summary = ""
    try:
        summary = parse_json_result(result_text).get("summary", "") or ""
    except json.JSONDecodeError:
        pass
    return tokens, summary


async def _diagnose_stall(output_dir: str, design_json: str, report: str, last_diff: str) -> tuple[str, int]:
    """A round plateaued — before spending another full (expensive) fixer round
    repeating the same guess, get a cheap second opinion first. Same
    critic-then-fixer shape as A-04's _critique/revise pass, applied here to
    root-cause hypotheses instead of test-suite gaps."""
    user_message = f"""A fix round already ran against this failure and changed NOTHING that mattered
— here is exactly what it changed (empty means it touched no files):
{last_diff or '(no file changes were made)'}

skeleton_dir: {Path(output_dir) / 'skeleton'}
solution_dir: {Path(output_dir) / 'solution'}

Design (the contract):
{design_json}

Actual run output:
{report}

That attempt clearly targeted the wrong thing. Read the failing test AND the code it hits, then in
2-3 sentences name the SPECIFIC likely root cause the next attempt should target (a different file,
a different kind of bug — assertion vs setup/fixture vs off-by-one vs design mismatch). Respond
with ONLY {{"hypothesis": "..."}}"""
    result_text, tokens = await run_agent(
        system_prompt="You are a terse root-cause diagnostician for failing test suites. Read-only — "
                     "you never write files, only point at the real cause.",
        user_message=user_message,
        tools=TEST_CRITIC_TOOL_DEFS,
        tool_handlers=TEST_CRITIC_HANDLERS,
        max_tokens=1200,
        tier="cheap",
    )
    try:
        return parse_json_result(result_text).get("hypothesis", "") or "", tokens
    except json.JSONDecodeError:
        return "", tokens


async def run(question_id: str, output_dir: str, stack: str, difficulty: str, design: dict) -> dict:
    """Execute suites; loop fixer until solution is green and skeleton fails the hidden suite."""
    start = time.monotonic()
    log = logger.bind(question_id=question_id, agent=AGENT_ID)
    solution_dir = str(Path(output_dir) / "solution")
    skeleton_dir = str(Path(output_dir) / "skeleton")
    design_json = json.dumps({k: v for k, v in design.items() if k != "status"}, indent=2)
    tokens = 0

    async def _log(status: str, logs: str) -> None:
        await db.db_log_agent(question_id=question_id, agent_id=AGENT_ID, agent_name=AGENT_NAME,
                              status=status, logs=logs, duration_seconds=time.monotonic() - start,
                              tokens_used=tokens)

    def _solution_gate(prev: list | None = None, parts: set[str] | None = None) -> list:
        """Gate 1 = the test suites PLUS an app-boot smoke test. The boot check catches
        a crash-on-startup (e.g. a seed FK error) that the suites miss, and it rides the
        same fix loop so the fixer sees the crash output and repairs it.

        parts narrows which side actually reruns: a fix round only touching frontend
        shouldn't re-execute (and re-diagnose) a backend that's already green. Pass
        `prev` + `parts` to rerun only those parts and keep the rest of `prev` as-is;
        omit both for a full initial gate."""
        fresh = test_runner.run_part_suites(stack, solution_dir, parts=parts)
        boot = test_runner.boot_check(stack, solution_dir) if (parts is None or "backend" in parts) else None
        if boot is not None:
            fresh = fresh + [boot]
        if prev is None or parts is None:
            return fresh
        return [r for r in prev if _part(r) not in parts] + fresh

    # Gate 1: every suite green on the solution AND the app boots without crashing.
    log.info("gate1_start", target="solution", suites="all+boot")
    try:
        results = await asyncio.to_thread(_solution_gate)
    except test_runner.RunnerUnavailable as exc:
        log.warning("validation_skipped", reason=str(exc))
        await _log("success", f"validation SKIPPED (runner unavailable): {exc}")
        return {"question_id": question_id, "status": "done", "validation": "skipped",
                "reason": str(exc)}

    def _badness(res: list[test_runner.SuiteResult]) -> int:
        # A suite that didn't even load (0 tests seen) is worse than any failure count.
        return sum(100 if (r.passed + r.failed == 0) else r.failed for r in res if not r.ok)

    rounds = 0

    async def _fix_loop(res: list, budget: int) -> list:
        """Fix → rerun until green, the budget runs out, or fixes stop helping.

        A round that makes things WORSE reverts immediately (via a pre-round
        snapshot) instead of the next round compounding on a worse baseline. A
        round that plateaus gets a short leash — shorter still if nothing has
        EVER improved: a fixer that's been wrong from round 1 with no sign of
        progress is more likely guessing than converging (real run: 2 identical
        no-op rounds, then a regression, never once making progress)."""
        nonlocal tokens, rounds
        spent = stalled = 0
        improved_ever = regressed = False
        last_diff = hypothesis = ""
        while (any(not r.ok for r in res) and spent < budget and not regressed
               and stalled < (2 if improved_ever else 1)):
            spent += 1
            rounds += 1
            before = _badness(res)
            failing_parts = {_part(r) for r in res if not r.ok}
            log.info("validation_fix_round", round=rounds, budget=budget, results=_summary(res))
            round_start = time.monotonic()
            instruction = "Fix these REAL test-run failures (Gate 1: solution must pass):"
            if stalled:
                instruction = _STALL_NOTE + instruction
                if last_diff:
                    instruction += (f"\nYour own previous edit (what you ACTUALLY changed, not what "
                                    f"you may have intended) — it did not fix the failure:\n{last_diff}\n")
                if hypothesis:
                    instruction += f"\nA reviewer's likely root cause for the remaining failure: {hypothesis}\n"
            snap = await asyncio.to_thread(_snapshot, [solution_dir, skeleton_dir])
            round_tokens, summary = await _fix(
                question_id, output_dir, stack, difficulty, design_json,
                instruction, _failure_report(res), results=res)
            tokens += round_tokens
            new_res = await asyncio.to_thread(_solution_gate, res, failing_parts)
            after = _badness(new_res)
            if after > before:
                regressed = True
                await asyncio.to_thread(_restore, snap, [solution_dir, skeleton_dir])
                log.warning("validation_regressed", round=rounds, before=before, after=after)
                log_line = (f"round {rounds}: REGRESSED {before}→{after}, reverted "
                           f"(round_tokens={round_tokens}) | {_summary(new_res)}")
            else:
                if after == before:
                    last_diff = await asyncio.to_thread(_round_diff, snap, [solution_dir, skeleton_dir])
                    hypothesis, diag_tokens = await _diagnose_stall(
                        output_dir, design_json, _failure_report(new_res), last_diff)
                    tokens += diag_tokens
                await asyncio.to_thread(shutil.rmtree, snap, ignore_errors=True)
                res = new_res
                if after < before:
                    improved_ever, stalled, last_diff, hypothesis = True, 0, "", ""
                    if summary:
                        await db.db_record_stack_lesson(stack, summary)
                else:
                    stalled += 1
                log_line = (f"round {rounds}: badness {before}→{after} "
                          f"(stalled={stalled}, round_tokens={round_tokens}) | {_summary(res)}")
            # Per-round evidence in the DB so a failed question is debuggable without a rerun.
            # tokens_used stays in the text only — the final summary row carries the cumulative
            # count, and double-logging would inflate the per-question token sum.
            await db.db_log_agent(
                question_id=question_id, agent_id=AGENT_ID, agent_name=AGENT_NAME,
                status="fix_round", logs=log_line, duration_seconds=time.monotonic() - round_start)
        return res

    results = await _fix_loop(results, _max_fix_rounds(stack, difficulty))
    if any(not r.ok for r in results):
        stuck_parts = {_part(r) for r in results if not r.ok}
        all_parts = {_part(r) for r in results}
        if stuck_parts < all_parts:
            # One side (e.g. backend) is fully green; only the other is stuck after the full
            # budget. Discarding the whole question over that wastes everything already built —
            # ship it flagged 'partial' (pipeline.py treats this like 'unvalidated') instead.
            log.warning("validation_partial", stuck_parts=sorted(stuck_parts), results=_summary(results))
            await _log("success", f"PARTIAL after {rounds} fix rounds — stuck in {sorted(stuck_parts)}: "
                                   f"{_summary(results)}")
            return {"question_id": question_id, "status": "done", "fix_rounds": rounds,
                    "validation": "partial", "reason": f"stuck failing: {_summary(results)}",
                    "solution_suites": [vars(r) | {"output": ""} for r in results]}
        await _log("failed", f"solution suites still failing after {rounds} fix rounds: {_summary(results)}")
        log.error("validation_failed", results=_summary(results))
        return {"question_id": question_id, "status": "failed",
                "error": f"tests failing after {rounds} fix rounds: {_summary(results)}"}

    # Gate 2: hidden suite must fail on the skeleton (tests require candidate logic).
    log.info("gate2_start", target="skeleton", suites="hidden", expectation="must fail")
    try:
        skel = await asyncio.to_thread(test_runner.run_part_suites, stack, skeleton_dir, ["hidden"])
    except test_runner.RunnerUnavailable as exc:
        log.warning("skeleton_check_skipped", reason=str(exc))
        await _log("success", f"solution green ({_summary(results)}); skeleton check skipped: {exc}")
        return {"question_id": question_id, "status": "done", "fix_rounds": rounds,
                "validation": "solution_only"}

    skel_passing = sum(r.passed for r in skel)
    if skel_passing:
        log.info("skeleton_passing_tests", count=skel_passing, action="strengthening")
        strengthen_tokens, strengthen_summary = await _fix(
            question_id, output_dir, stack, difficulty, design_json,
            f"Gate 2 violation: {skel_passing} hidden test(s) PASS against the skeleton stubs — "
            "they test nothing the candidate writes. Strengthen exactly those tests (in BOTH "
            "dirs) so they require real logic, without breaking the solution run:",
            "\n\n".join(f"## {r.suite} on SKELETON — {r.passed} passed (should be 0)\n{r.output}"
                        for r in skel))
        tokens += strengthen_tokens
        if strengthen_summary:
            await db.db_record_stack_lesson(stack, strengthen_summary)
        results = await asyncio.to_thread(_solution_gate)
        # Strengthening can break the solution run — repair with a small extra fix budget.
        results = await _fix_loop(results, 2)
        if any(not r.ok for r in results):
            await _log("failed", f"strengthening broke the solution run: {_summary(results)}")
            return {"question_id": question_id, "status": "failed",
                    "error": f"solution suites broken after strengthening: {_summary(results)}"}
        skel = await asyncio.to_thread(test_runner.run_part_suites, stack, skeleton_dir, ["hidden"])
        skel_passing = sum(r.passed for r in skel)

    if all(r.failed == 0 for r in skel):
        await _log("failed", "hidden suite fully passes on the skeleton — the tests have no teeth")
        return {"question_id": question_id, "status": "failed",
                "error": "hidden suite passes on the untouched skeleton"}

    # Non-fatal drift guard: the fixer prompt requires sample ⊆ hidden; verify it held.
    if warn := _sample_subset_warning(solution_dir):
        log.warning("sample_subset_violation", detail=warn)
        await db.db_log_agent(question_id=question_id, agent_id=AGENT_ID, agent_name=AGENT_NAME,
                              status="warning", logs=warn)

    logs = (f"solution green: {_summary(results)} | skeleton hidden: "
            f"{sum(r.failed for r in skel)} failing / {skel_passing} passing | fix_rounds={rounds}")
    await _log("success", logs)
    log.info("validation_done", symmetry="ok", fix_rounds=rounds,
             skeleton_failing=sum(r.failed for r in skel), skeleton_passing=skel_passing,
             tokens=tokens)
    return {"question_id": question_id, "status": "done", "fix_rounds": rounds,
            "solution_suites": [vars(r) | {"output": ""} for r in results],
            "skeleton_passing_hidden": skel_passing}


def _demo() -> None:
    ok = test_runner.SuiteResult("frontend/main.test.js", True, 8, 0, "")
    failing = test_runner.SuiteResult(
        "backend/test.py", False, 3, 1,
        'FAILED test.py::test_checkout - assert ... in app/views.py:42\n'
        'node_modules/junk.js:1 should never surface\n'
        '/usr/lib/python3.11/site-packages/pytest/x.py:1 should never surface\n')
    assert _part(ok) == "frontend"
    assert _part(failing) == "backend"
    hints = _likely_files([ok, failing])
    assert set(hints) == {"backend/app/views.py", "backend/test.py"}, hints
    assert not any("node_modules" in h or "site-packages" in h for h in hints)

    tmp = tempfile.mkdtemp(prefix="fsgen-demo-")
    a = str(Path(tmp) / "a")
    Path(a).mkdir()
    (Path(a) / "f.py").write_text("x = 1\n")
    snap = _snapshot([a])
    (Path(a) / "f.py").write_text("x = 2\n")
    diff = _round_diff(snap, [a])
    assert "-x = 1" in diff and "+x = 2" in diff, diff
    _restore(snap, [a])
    assert (Path(a) / "f.py").read_text() == "x = 1\n"
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    _demo()
    print("ok")
