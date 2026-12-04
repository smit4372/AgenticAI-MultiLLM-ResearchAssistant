from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ResearchJob
from app.db.session import get_db
from app.schemas import JobCreate, JobResponse, JobStatus


class JobService:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _as_utc(value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)

        return value.astimezone(UTC)

    @classmethod
    def _to_response(cls, job: ResearchJob) -> JobResponse:
        return JobResponse(
            id=job.id,
            question=job.question,
            status=JobStatus(job.status),
            created_at=cls._as_utc(job.created_at),
            updated_at=cls._as_utc(job.updated_at),
        )

    def create_job(self, payload: JobCreate) -> JobResponse:
        job = ResearchJob(
            question=payload.question,
            status=JobStatus.PENDING.value,
        )

        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)

        return self._to_response(job)

    def list_jobs(self) -> list[JobResponse]:
        statement = select(ResearchJob).order_by(
            ResearchJob.created_at.desc(),
            ResearchJob.id.desc(),
        )

        jobs = self.db.scalars(statement).all()

        return [self._to_response(job) for job in jobs]

    def get_job(self, job_id: UUID) -> JobResponse | None:
        job = self.db.get(ResearchJob, job_id)

        if job is None:
            return None

        return self._to_response(job)

    def get_report(self, job_id: UUID) -> str | None:
        job = self.db.get(ResearchJob, job_id)

        if job is None:
            return None

        return job.report


def get_job_service(
    db: Annotated[Session, Depends(get_db)],
) -> JobService:
    return JobService(db)
