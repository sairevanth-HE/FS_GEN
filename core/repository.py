"""Async CRUD repository — single source of truth for all DB operations."""

from __future__ import annotations

from datetime import datetime, timedelta

import structlog
from sqlalchemy import func, select

from core.orm import AgentLog, Question, QuestionFile, StackLesson, get_session

logger = structlog.getLogger(__name__)


async def create_question(
    question_id: str,
    tech_stack: str,
    difficulty: str,
    domain: str | None,
    output_dir: str,
) -> dict:
    async with get_session() as session:
        q = Question(
            question_id=question_id,
            tech_stack=tech_stack,
            difficulty=difficulty,
            domain=domain,
            output_dir=output_dir,
            status="generating",
        )
        session.add(q)
    return {"question_id": question_id, "status": "generating"}


async def update_question_status(question_id: str, status: str) -> dict:
    async with get_session() as session:
        result = await session.execute(
            select(Question).where(Question.question_id == question_id)
        )
        q = result.scalar_one_or_none()
        if q:
            q.status = status
            q.updated_at = datetime.utcnow()
    return {"question_id": question_id, "status": status}


async def finalize_question(
    question_id: str,
    domain: str,
    entities: list,
    core_business_rule: str,
    problem_statement: str,
    status: str = "complete",
) -> dict:
    """Record the ledger fields + problem statement and mark the question done.

    status is "complete" for a validated question, "unvalidated" when the test
    suites could not be executed on this machine (recover with --revalidate)."""
    async with get_session() as session:
        result = await session.execute(
            select(Question).where(Question.question_id == question_id)
        )
        q = result.scalar_one_or_none()
        if q:
            q.domain = domain
            q.entities = entities
            q.core_business_rule = core_business_rule
            q.problem_statement = problem_statement
            q.status = status
            q.updated_at = datetime.utcnow()
    return {"question_id": question_id, "status": status}


async def get_question(question_id: str) -> dict | None:
    async with get_session() as session:
        result = await session.execute(
            select(Question).where(Question.question_id == question_id)
        )
        q = result.scalar_one_or_none()
        if not q:
            return None
        return {
            "question_id": q.question_id,
            "tech_stack": q.tech_stack,
            "difficulty": q.difficulty,
            "domain": q.domain,
            "entities": q.entities,
            "core_business_rule": q.core_business_rule,
            "status": q.status,
            "output_dir": q.output_dir,
        }


async def sum_agent_tokens(question_id: str) -> int:
    """Total tokens spent on this question across every agent call."""
    async with get_session() as session:
        result = await session.execute(
            select(func.coalesce(func.sum(AgentLog.tokens_used), 0))
            .where(AgentLog.question_id == question_id)
        )
        return int(result.scalar_one())


async def list_questions(limit: int | None = None) -> list[dict]:
    """Return the ledger: every question's stack/difficulty/domain/entities/rule."""
    async with get_session() as session:
        stmt = select(Question).order_by(Question.created_at.desc())
        if limit:
            stmt = stmt.limit(limit)
        result = await session.execute(stmt)
        return [
            {
                "question_id": q.question_id,
                "tech_stack": q.tech_stack,
                "difficulty": q.difficulty,
                "domain": q.domain,
                "entities": q.entities,
                "core_business_rule": q.core_business_rule,
                "status": q.status,
                "output_dir": q.output_dir,
                "created_at": str(q.created_at),
            }
            for q in result.scalars().all()
        ]


async def log_agent(
    question_id: str,
    agent_id: str,
    agent_name: str,
    status: str,
    logs: str = "",
    duration_seconds: float | None = None,
    tokens_used: int | None = None,
) -> dict:
    async with get_session() as session:
        session.add(AgentLog(
            question_id=question_id,
            agent_id=agent_id,
            agent_name=agent_name,
            status=status,
            logs=logs or None,
            duration_seconds=duration_seconds,
            tokens_used=tokens_used,
        ))
    return {"question_id": question_id, "agent_id": agent_id, "status": status}


async def record_stack_lesson(stack: str, lesson: str) -> None:
    """Upsert by exact lesson text: a repeat occurrence bumps hits instead of
    adding a duplicate row, so the read side can rank by recurrence."""
    async with get_session() as session:
        result = await session.execute(
            select(StackLesson).where(StackLesson.stack == stack, StackLesson.lesson == lesson)
        )
        row = result.scalar_one_or_none()
        if row:
            row.hits += 1
            row.last_seen = datetime.utcnow()
        else:
            session.add(StackLesson(stack=stack, lesson=lesson))


async def get_stack_lessons(stack: str, limit: int = 8) -> list[str]:
    """Top lessons for this stack, most-recurring first."""
    async with get_session() as session:
        result = await session.execute(
            select(StackLesson.lesson)
            .where(StackLesson.stack == stack)
            .order_by(StackLesson.hits.desc(), StackLesson.last_seen.desc())
            .limit(limit)
        )
        return list(result.scalars().all())


async def sweep_stale_generating(older_than_minutes: int = 60) -> list[str]:
    """A crash/kill mid-run never calls _fail(), so its row sits at status
    'generating' forever. Mark anything untouched past the TTL as 'failed' so
    the ledger doesn't accumulate zombie rows that look in-progress."""
    cutoff = datetime.utcnow() - timedelta(minutes=older_than_minutes)
    async with get_session() as session:
        result = await session.execute(
            select(Question).where(Question.status == "generating", Question.updated_at < cutoff)
        )
        rows = result.scalars().all()
        for q in rows:
            q.status = "failed"
            q.updated_at = datetime.utcnow()
        return [q.question_id for q in rows]


async def save_file_manifest(question_id: str, files: list[dict]) -> dict:
    """files: [{"relative_path": str, "part": "skeleton"|"solution"|"root"}, ...]"""
    async with get_session() as session:
        for f in files:
            session.add(QuestionFile(
                question_id=question_id,
                relative_path=f["relative_path"],
                part=f["part"],
            ))
    return {"question_id": question_id, "files_logged": len(files)}
