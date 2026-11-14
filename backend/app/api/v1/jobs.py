from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import current_user
from app.errors import ProblemError
from app.models import Job, User
from app.schemas.submissions import JobOut, JobResultOut
from app.services.revisions import job_out

router = APIRouter(tags=["jobs"])
EXCLUDE = {"response_model_exclude_unset": True}


def _own_job(db: Session, job_id: str, user: User) -> Job:
    job = db.get(Job, job_id)
    if job is None or job.owner_id != user.id:
        raise ProblemError(404, "not_found", "No such job.")
    return job


@router.get("/jobs/{job_id}/status", response_model=JobOut, **EXCLUDE)
def get_job_status(job_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> JobOut:
    return job_out(_own_job(db, job_id, user))


@router.get("/jobs/{job_id}/result", response_model=JobResultOut, **EXCLUDE)
def get_job_result(job_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    job = _own_job(db, job_id, user)
    if job.status != "completed":
        raise ProblemError(409, "conflict", "This job has not completed.")
    return job.result
