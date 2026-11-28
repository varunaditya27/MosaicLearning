from __future__ import annotations

import asyncio
import json
import time
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.db import get_db
from app.deps import current_user
from app.errors import ProblemError
from app.models import Job, User
from app.schemas.base import Page
from app.schemas.submissions import JobOut, JobResultOut, MessageResultOut
from app.services.pagination import paginate
from app.services.revisions import cancel, job_out

router = APIRouter(tags=["jobs"])
EXCLUDE = {"response_model_exclude_unset": True}
STREAM_CHECK_SECONDS = 1.0  # how often the server looks at the job row on behalf of one open stream
KEEP_ALIVE_SECONDS = 15.0
TERMINAL = ("completed", "failed", "cancelled")
JobStatus = Literal["queued", "running", "completed", "failed", "cancelled"]


def _own_job(db: Session, job_id: str, user: User) -> Job:
    job = db.get(Job, job_id)
    if job is None or job.owner_id != user.id:
        raise ProblemError(404, "not_found", "No such job.")
    return job


@router.get("/jobs", response_model=Page[JobOut], **EXCLUDE)
def list_jobs(status: JobStatus | None = None, cursor: str | None = None, limit: int = Query(20, ge=1, le=100),
              user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    stmt = select(Job).where(Job.owner_id == user.id)
    if status:
        stmt = stmt.where(Job.status == status)
    rows, next_cursor = paginate(db, stmt, Job.id, cursor, limit)
    return {"items": [job_out(j) for j in rows], "next_cursor": next_cursor}


@router.post("/jobs/{job_id}/cancel", response_model=JobOut, **EXCLUDE)
def cancel_job(job_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> JobOut:
    return job_out(cancel(db, _own_job(db, job_id, user)))


@router.get("/jobs/{job_id}/status", response_model=JobOut, **EXCLUDE)
def get_job_status(job_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> JobOut:
    return job_out(_own_job(db, job_id, user))


@router.get("/jobs/{job_id}/result", response_model=JobResultOut | MessageResultOut, **EXCLUDE)
def get_job_result(job_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    job = _own_job(db, job_id, user)
    if job.status != "completed":
        raise ProblemError(409, "conflict", "This job has not completed.")
    return job.result


def _event(number: int, name: str, data: dict) -> str:
    return f"id: {number}\nevent: {name}\ndata: {json.dumps(data)}\n\n"


def _read(sessions: sessionmaker, job_id: str) -> Job | None:
    with sessions() as db:
        return db.get(Job, job_id)


async def _job_events(sessions: sessionmaker, job_id: str):
    """The contract's stream: `snapshot` first, then `stage` as the stage changes, then one terminal event and the end.
    Progress is read from the job's row, so a reconnecting client needs nothing replayed."""
    job = await asyncio.to_thread(_read, sessions, job_id)
    number = 1
    yield _event(number, "snapshot", {"job": job_out(job).model_dump(mode="json")})
    stage, last_write = job.stage, time.monotonic()
    while job is not None and job.status not in TERMINAL:
        await asyncio.sleep(STREAM_CHECK_SECONDS)
        job = await asyncio.to_thread(_read, sessions, job_id)
        if job is None:
            return
        if job.stage and job.stage != stage:
            stage, number, last_write = job.stage, number + 1, time.monotonic()
            yield _event(number, "stage", {"stage": job.stage, "state": "started"})
        elif job.status not in TERMINAL and time.monotonic() - last_write >= KEEP_ALIVE_SECONDS:
            last_write = time.monotonic()
            yield ": keep-alive\n\n"
    if job.status == "completed":
        yield _event(number + 1, "completed", {"result": job.result})
    elif job.status == "cancelled":
        yield _event(number + 1, "cancelled", {})
    else:
        yield _event(number + 1, "failed", {"error": job.error})


@router.get("/jobs/{job_id}/stream")
def stream_job(job_id: str, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)) -> StreamingResponse:
    _own_job(db, job_id, user)
    return StreamingResponse(_job_events(request.app.state.sessions, job_id), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"})
