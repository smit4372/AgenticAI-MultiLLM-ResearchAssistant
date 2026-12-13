from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.db.models import ResearchJob, User
from app.schemas import JobStatus

MAX_EXECUTION_ATTEMPTS = 2
STALE_JOB_SECONDS = 360
REDISPATCH_SECONDS = 120
RECOVERY_BATCH_SIZE = 50
DAILY_RESEARCH_LIMIT = 5


class QuotaExceededError(Exception):
    pass


class RecoveryService:
    def __init__(self, db: Session):
        self.db = db

    def request_execution(
        self,
        job_id: UUID,
        user_id: UUID,
    ) -> bool:
        # Serialize submission requests for this user.
        user = self.db.scalar(select(User).where(User.id == user_id).with_for_update())

        if user is None:
            self.db.rollback()
            return False

        job = self.db.scalar(
            select(ResearchJob)
            .where(
                ResearchJob.id == job_id,
                ResearchJob.user_id == user_id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        if (
            job is None
            or job.status != JobStatus.PENDING.value
            or job.attempt_count >= MAX_EXECUTION_ATTEMPTS
        ):
            self.db.rollback()
            return False

        now = datetime.now(UTC)

        if job.submitted_at is None:
            day_start = now.replace(
                hour=0,
                minute=0,
                second=0,
                microsecond=0,
            )

            day_end = day_start + timedelta(days=1)

            count = self.db.scalar(
                select(func.count())
                .select_from(ResearchJob)
                .where(
                    ResearchJob.user_id == user_id,
                    ResearchJob.submitted_at >= day_start,
                    ResearchJob.submitted_at < day_end,
                )
            )

            if count >= DAILY_RESEARCH_LIMIT:
                self.db.rollback()

                raise QuotaExceededError("Daily research quota exceeded")

            job.submitted_at = now

        job.queued_at = now
        job.updated_at = now

        self.db.commit()

        return True

    def recover_stale_jobs(self) -> int:
        now = datetime.now(UTC)
        cutoff = now - timedelta(seconds=STALE_JOB_SECONDS)

        stale_conditions = (
            ResearchJob.status == JobStatus.RUNNING.value,
            ResearchJob.started_at <= cutoff,
            ResearchJob.user_id.is_not(None),
        )

        # Jobs with remaining attempts become pending again.
        retry_statement = (
            update(ResearchJob)
            .where(
                *stale_conditions,
                ResearchJob.attempt_count < MAX_EXECUTION_ATTEMPTS,
            )
            .values(
                status=JobStatus.PENDING.value,
                execution_token=None,
                started_at=None,
                finished_at=None,
                queued_at=now,
                updated_at=now - timedelta(seconds=REDISPATCH_SECONDS),
                report=None,
                error_message=None,
            )
        )

        retried = self.db.execute(
            retry_statement.execution_options(
                synchronize_session=False,
            )
        )

        # Exhausted jobs become permanently failed.
        fail_statement = (
            update(ResearchJob)
            .where(
                *stale_conditions,
                ResearchJob.attempt_count >= MAX_EXECUTION_ATTEMPTS,
            )
            .values(
                status=JobStatus.FAILED.value,
                execution_token=None,
                report=None,
                error_message="Execution attempts exhausted",
                finished_at=now,
                updated_at=now,
            )
        )

        failed = self.db.execute(
            fail_statement.execution_options(
                synchronize_session=False,
            )
        )
        self.db.commit()
        self.db.expire_all()

        return retried.rowcount + failed.rowcount

    def claim_dispatch_candidates(self) -> list[UUID]:
        now = datetime.now(UTC)
        cutoff = now - timedelta(seconds=REDISPATCH_SECONDS)

        statement = (
            select(ResearchJob.id)
            .where(
                ResearchJob.status == JobStatus.PENDING.value,
                ResearchJob.queued_at.is_not(None),
                ResearchJob.updated_at <= cutoff,
                ResearchJob.attempt_count < MAX_EXECUTION_ATTEMPTS,
                ResearchJob.user_id.is_not(None),
            )
            .order_by(ResearchJob.updated_at)
            .limit(RECOVERY_BATCH_SIZE)
            .with_for_update(skip_locked=True)
        )

        job_ids = list(self.db.scalars(statement).all())

        if job_ids:
            self.db.execute(
                update(ResearchJob).where(ResearchJob.id.in_(job_ids)).values(updated_at=now)
            )

        self.db.commit()

        return job_ids
