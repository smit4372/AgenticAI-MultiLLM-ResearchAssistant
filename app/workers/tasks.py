import logging
from uuid import UUID

from kombu.exceptions import OperationalError

from app.db.session import get_session_factory
from app.services.recovery import RecoveryService
from app.services.research import (
    JobNotFoundError,
    JobStateError,
    ResearchService,
)
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(
    name="research.execute",
    acks_late=True,
)
def execute_research_job(job_id: str) -> None:
    parsed_id = UUID(job_id)

    with get_session_factory()() as session:
        service = ResearchService(session)

        try:
            job = service.execute(parsed_id)

        except (JobNotFoundError, JobStateError):
            logger.warning(
                "Skipping unavailable or non-pending job %s",
                job_id,
            )
            return

        logger.info(
            "Research job %s finished with status %s",
            job_id,
            job.status,
        )


@celery_app.task(name="research.recover")
def recover_research_jobs() -> None:
    with get_session_factory()() as session:
        service = RecoveryService(session)

        recovered = service.recover_stale_jobs()
        job_ids = service.claim_dispatch_candidates()

    if recovered:
        logger.info(
            "Recovered %s stale research jobs",
            recovered,
        )

    for job_id in job_ids:
        try:
            execute_research_job.apply_async(
                args=[str(job_id)],
                retry=False,
            )

            logger.info(
                "Redispatched research job %s",
                job_id,
            )

        except OperationalError:
            logger.warning(
                "Redispatch unavailable for job %s",
                job_id,
            )


@celery_app.task(
    name="research.hard_timeout_probe",
    soft_time_limit=3,
    time_limit=5,
)
def hard_timeout_probe():
    import time

    from celery.exceptions import SoftTimeLimitExceeded

    try:
        time.sleep(20)

    except SoftTimeLimitExceeded:
        time.sleep(20)
