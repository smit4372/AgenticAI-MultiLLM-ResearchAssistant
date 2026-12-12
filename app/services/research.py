import logging
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from celery.exceptions import SoftTimeLimitExceeded
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.db.models import ResearchJob
from app.schemas import JobStatus
from app.services.recovery import MAX_EXECUTION_ATTEMPTS
from core.orchestrator import Orchestrator

logger = logging.getLogger(__name__)


class JobNotFoundError(Exception):
    pass


class JobStateError(Exception):
    pass


class ResearchService:
    def __init__(
        self,
        db: Session,
        output_dir: Path | str = Path("outputs"),
    ):
        self.db = db
        self.output_dir = Path(output_dir)

    def execute(self, job_id: UUID) -> ResearchJob:
        job = self.db.get(ResearchJob, job_id)

        if job is None:
            raise JobNotFoundError("Research job not found")

        question = job.question
        execution_token = uuid4()
        now = datetime.now(UTC)

        # Atomically claim the pending job.
        statement = (
            update(ResearchJob)
            .where(
                ResearchJob.id == job_id,
                ResearchJob.status == JobStatus.PENDING.value,
                ResearchJob.attempt_count < MAX_EXECUTION_ATTEMPTS,
            )
            .values(
                status=JobStatus.RUNNING.value,
                execution_token=execution_token,
                attempt_count=ResearchJob.attempt_count + 1,
                started_at=now,
                finished_at=None,
                error_message=None,
                report=None,
                updated_at=now,
            )
        )

        result = self.db.execute(statement)

        if result.rowcount != 1:
            self.db.rollback()
            raise JobStateError("Only pending jobs can be executed")

        self.db.commit()

        report = None
        error_message = None
        final_status = JobStatus.FAILED.value

        try:
            orchestrator = Orchestrator(
                output_dir=(self.output_dir / str(job_id) / str(execution_token)),
            )

            report_path = orchestrator.run(question)
            report = Path(report_path).read_text(encoding="utf-8")

            final_status = JobStatus.COMPLETED.value

        except SoftTimeLimitExceeded:
            logger.warning("Research job %s timed out", job_id)
            error_message = "Research execution timed out"

        except Exception as exc:  # noqa: BLE001
            logger.error(
                "Research job %s failed (%s)",
                job_id,
                type(exc).__name__,
            )
            error_message = "Research execution failed"

        # Only the current execution attempt can finalize the job.
        finished_at = datetime.now(UTC)

        statement = (
            update(ResearchJob)
            .where(
                ResearchJob.id == job_id,
                ResearchJob.status == JobStatus.RUNNING.value,
                ResearchJob.execution_token == execution_token,
            )
            .values(
                status=final_status,
                report=report,
                error_message=error_message,
                finished_at=finished_at,
                updated_at=finished_at,
            )
        )

        result = self.db.execute(statement)

        if result.rowcount != 1:
            self.db.rollback()
            raise JobStateError("Execution ownership lost")

        self.db.commit()
        self.db.refresh(job)

        return job
