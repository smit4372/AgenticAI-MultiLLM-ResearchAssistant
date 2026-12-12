from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from kombu.exceptions import OperationalError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas import JobCreate, JobResponse, JobStatus, ReportResponse
from app.security.rate_limit import limit_job_creation
from app.services.jobs import JobService, get_job_service
from app.services.recovery import (
    QuotaExceededError,
    RecoveryService,
)
from app.workers.tasks import execute_research_job

router = APIRouter(
    prefix="/api/v1/jobs",
    tags=["Research Jobs"],
)

JobServiceDependency = Annotated[
    JobService,
    Depends(get_job_service),
]


@router.post(
    "",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_job(
    payload: JobCreate,
    service: JobServiceDependency,
) -> JobResponse:
    limit_job_creation(str(service.user_id))

    return service.create_job(payload)


@router.get("", response_model=list[JobResponse])
def list_jobs(
    service: JobServiceDependency,
) -> list[JobResponse]:
    return service.list_jobs()


@router.get("/{job_id}", response_model=JobResponse)
def get_job(
    job_id: UUID,
    service: JobServiceDependency,
) -> JobResponse:
    job = service.get_job(job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Research job not found",
        )

    return job


@router.get("/{job_id}/report", response_model=ReportResponse)
def get_report(
    job_id: UUID,
    service: JobServiceDependency,
) -> ReportResponse:
    job = service.get_job(job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Research job not found",
        )

    if job.status != JobStatus.COMPLETED:
        raise HTTPException(
            status_code=409,
            detail="Research report is not ready",
        )

    report = service.get_report(job_id)

    if report is None:
        raise HTTPException(
            status_code=404,
            detail="Research report not found",
        )

    return ReportResponse(
        job_id=job_id,
        report=report,
    )


@router.post(
    "/{job_id}/execute",
    response_model=JobResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def execute_job(
    job_id: UUID,
    service: JobServiceDependency,
    db: Annotated[Session, Depends(get_db)],
) -> JobResponse:
    job = service.get_job(job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Research job not found",
        )

    if job.status != JobStatus.PENDING:
        raise HTTPException(
            status_code=409,
            detail="Only pending jobs can be executed",
        )

    try:
        accepted = RecoveryService(db).request_execution(
            job_id,
            service.user_id,
        )

    except QuotaExceededError as exc:
        raise HTTPException(
            status_code=429,
            detail=str(exc),
        ) from exc

    if not accepted:
        raise HTTPException(
            status_code=409,
            detail="Job cannot be submitted for execution",
        )

    try:
        execute_research_job.apply_async(
            args=[str(job_id)],
            retry=False,
        )

    except OperationalError as exc:
        raise HTTPException(
            status_code=503,
            detail="Research queue temporarily unavailable; execution request saved",
        ) from exc

    return job
