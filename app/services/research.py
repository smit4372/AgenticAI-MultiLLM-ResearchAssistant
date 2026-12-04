import logging
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.db.models import ResearchJob
from app.schemas import JobStatus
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

        # Atomically claim the pending job.
        statement = (
            update(ResearchJob)
            .where(
                ResearchJob.id == job_id,
                ResearchJob.status == JobStatus.PENDING.value,
            )
            .values(
                status=JobStatus.RUNNING.value,
                updated_at=datetime.now(UTC),
            )
        )

        result = self.db.execute(statement)

        if result.rowcount != 1:
            self.db.rollback()
            raise JobStateError("Only pending jobs can be executed")

        self.db.commit()

        try:
            orchestrator = Orchestrator(
                output_dir=self.output_dir / str(job_id),
            )

            report_path = orchestrator.run(question)

            report = Path(report_path).read_text(encoding="utf-8")

            job.status = JobStatus.COMPLETED.value
            job.report = report
            job.error_message = None

        except Exception as exc:  # noqa: BLE001
            logger.error(
                "Research job %s failed (%s)",
                job_id,
                type(exc).__name__,
            )

            job.status = JobStatus.FAILED.value
            job.report = None
            job.error_message = "Research execution failed"

        job.updated_at = datetime.now(UTC)

        self.db.commit()
        self.db.refresh(job)

        return job
