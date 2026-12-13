import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier, Event
from unittest.mock import patch
from uuid import uuid4

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.db.models import ResearchJob, User
from app.schemas import JobCreate
from app.services.jobs import JobService
from app.services.recovery import (
    DAILY_RESEARCH_LIMIT,
    MAX_EXECUTION_ATTEMPTS,
    QuotaExceededError,
    RecoveryService,
)
from app.services.research import JobStateError, ResearchService
from app.workers.tasks import (
    execute_research_job,
    recover_research_jobs,
)

load_dotenv()

pytestmark = pytest.mark.postgres


@pytest.fixture
def postgres_factory():
    if os.getenv("RUN_POSTGRES_TESTS") != "1":
        pytest.skip("PostgreSQL tests are opt-in")

    url = os.environ["TEST_DATABASE_URL"]
    parsed = make_url(url)

    if parsed.database != "autoresearch_test":
        pytest.fail("Refusing to test against a non-test database")

    if parsed.host not in {"localhost", "127.0.0.1"}:
        pytest.fail("Only local test databases are permitted")

    engine = create_engine(url, pool_pre_ping=True)

    factory = sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    try:
        yield factory
    finally:
        engine.dispose()


@pytest.fixture
def create_job(postgres_factory):
    created_ids = []

    with postgres_factory() as session:
        user = User(
            email=f"{uuid4()}@example.com",
            password_hash="unused-test-hash",
        )

        session.add(user)
        session.commit()
        session.refresh(user)

        user_id = user.id

    def create(question):
        with postgres_factory() as session:
            job = JobService(
                session,
                user_id=user_id,
            ).create_job(JobCreate(question=question))

            created_ids.append(job.id)

            return job.id

    try:
        yield create

    finally:
        with postgres_factory() as session:
            for job_id in created_ids:
                job = session.get(
                    ResearchJob,
                    job_id,
                )

                if job is not None:
                    session.delete(job)

            session.flush()

            user = session.get(User, user_id)

            if user is not None:
                session.delete(user)

            session.commit()


def test_postgres_job_persistence(postgres_factory, create_job):
    job_id = create_job("Explain PostgreSQL transactions.")

    with postgres_factory() as session:
        record = session.get(ResearchJob, job_id)
        job = JobService(
            session,
            user_id=record.user_id,
        ).get_job(job_id)

        assert job is not None
        assert job.id == job_id
        assert job.status == "pending"
        assert job.created_at.tzinfo is not None


def test_postgres_rejects_invalid_status(postgres_factory, create_job):
    job_id = create_job("Explain database constraints.")

    with postgres_factory() as session:
        job = session.get(ResearchJob, job_id)
        job.status = "invalid_status"

        with pytest.raises(IntegrityError):
            session.commit()

        session.rollback()


def test_postgres_atomic_job_claim(postgres_factory, create_job, tmp_path):
    job_id = create_job("Explain concurrency control.")

    report_path = tmp_path / "report.md"
    report_path.write_text(
        "# Concurrent execution test",
        encoding="utf-8",
    )

    started = Event()
    release = Event()

    def fake_run(question):
        started.set()

        if not release.wait(timeout=10):
            raise RuntimeError("Test synchronization timed out")

        return str(report_path)

    def execute():
        with postgres_factory() as session:
            return (
                ResearchService(
                    session,
                    output_dir=tmp_path,
                )
                .execute(job_id)
                .status
            )

    with patch("app.services.research.Orchestrator") as mock_orch:
        mock_orch.return_value.run.side_effect = fake_run

        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(execute)

            try:
                assert started.wait(timeout=10)

                second = executor.submit(execute)

                with pytest.raises(JobStateError):
                    second.result(timeout=10)

            finally:
                release.set()

            assert first.result(timeout=10) == "completed"

        mock_orch.return_value.run.assert_called_once()

    with postgres_factory() as session:
        job = session.get(ResearchJob, job_id)

        assert job.status == "completed"
        assert job.report == "# Concurrent execution test"


def test_postgres_recover_interrupted_job(
    postgres_factory,
    create_job,
):
    job_id = create_job("Explain worker crash recovery.")

    with postgres_factory() as session:
        job = session.get(ResearchJob, job_id)
        job.status = "running"
        job.attempt_count = 1
        job.started_at = datetime.now(UTC) - timedelta(minutes=10)
        session.commit()

    with postgres_factory() as session:
        service = RecoveryService(session)

        service.recover_stale_jobs()

        job = session.get(ResearchJob, job_id)

        assert job.status == "pending"
        assert job.attempt_count == 1
        assert job.started_at is None
        assert job.queued_at is not None


def test_postgres_recovery_attempt_limit(
    postgres_factory,
    create_job,
):
    job_id = create_job("Explain retry budgets.")

    with postgres_factory() as session:
        job = session.get(ResearchJob, job_id)
        job.status = "running"
        job.attempt_count = MAX_EXECUTION_ATTEMPTS
        job.started_at = datetime.now(UTC) - timedelta(minutes=10)
        session.commit()

    with postgres_factory() as session:
        RecoveryService(session).recover_stale_jobs()

        job = session.get(ResearchJob, job_id)

        assert job.status == "failed"
        assert job.finished_at is not None
        assert job.error_message == ("Execution attempts exhausted")


def test_postgres_concurrent_dispatch(
    postgres_factory,
    create_job,
):
    from sqlalchemy import select

    job_id = create_job("Explain concurrent dispatch.")
    old = datetime.now(UTC) - timedelta(minutes=10)

    with postgres_factory() as session:
        job = session.get(ResearchJob, job_id)
        job.queued_at = old
        job.updated_at = old
        session.commit()

    with postgres_factory() as locked_session:
        locked_session.execute(
            select(ResearchJob).where(ResearchJob.id == job_id).with_for_update()
        ).scalar_one()

        with postgres_factory() as recovery_session:
            candidates = RecoveryService(recovery_session).claim_dispatch_candidates()

            assert job_id not in candidates

        locked_session.rollback()

    with postgres_factory() as session:
        candidates = RecoveryService(session).claim_dispatch_candidates()

        assert job_id in candidates

    with postgres_factory() as session:
        candidates = RecoveryService(session).claim_dispatch_candidates()

        assert job_id not in candidates


def test_postgres_concurrent_quota_enforcement(
    postgres_factory,
    create_job,
):
    job_ids = [
        create_job(f"Concurrent quota research {number}.")
        for number in range(DAILY_RESEARCH_LIMIT + 1)
    ]

    with postgres_factory() as session:
        job = session.get(ResearchJob, job_ids[0])
        user_id = job.user_id

        service = RecoveryService(session)

        for job_id in job_ids[:-2]:
            assert service.request_execution(
                job_id,
                user_id,
            )

    barrier = Barrier(2)

    def submit(job_id):
        with postgres_factory() as session:
            barrier.wait(timeout=10)

            try:
                accepted = RecoveryService(session).request_execution(
                    job_id,
                    user_id,
                )

                return "accepted" if accepted else "rejected"

            except QuotaExceededError:
                return "quota_exceeded"

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(submit, job_id) for job_id in job_ids[-2:]]

        results = [future.result(timeout=15) for future in futures]

    assert sorted(results) == [
        "accepted",
        "quota_exceeded",
    ]

    with postgres_factory() as session:
        submitted_count = sum(
            session.get(
                ResearchJob,
                job_id,
            ).submitted_at
            is not None
            for job_id in job_ids
        )

        assert submitted_count == DAILY_RESEARCH_LIMIT


def test_postgres_interrupted_job_reexecutes(
    postgres_factory,
    create_job,
    tmp_path,
):
    job_id = create_job("Explain interrupted job recovery.")

    old_token = uuid4()

    # Simulate an interrupted first execution.
    with postgres_factory() as session:
        job = session.get(ResearchJob, job_id)
        job.status = "running"
        job.attempt_count = 1
        job.execution_token = old_token
        job.started_at = datetime.now(UTC) - timedelta(minutes=10)
        job.submitted_at = datetime.now(UTC)

        session.commit()

    report_path = tmp_path / "recovered_report.md"

    report_path.write_text(
        "# Successfully recovered research",
        encoding="utf-8",
    )

    with (
        patch(
            "app.workers.tasks.get_session_factory",
            return_value=postgres_factory,
        ),
        patch("app.workers.tasks.execute_research_job.apply_async") as mock_publish,
        patch("app.services.research.Orchestrator") as mock_orch,
    ):
        mock_orch.return_value.run.return_value = str(report_path)

        # Run the maintenance recovery task.
        recover_research_jobs.run()

        mock_publish.assert_any_call(
            args=[str(job_id)],
            retry=False,
        )

        with postgres_factory() as session:
            job = session.get(ResearchJob, job_id)

            assert job.status == "pending"
            assert job.attempt_count == 1
            assert job.execution_token is None

        # Simulate delivery of the recovered task.
        execute_research_job.run(str(job_id))

        mock_orch.return_value.run.assert_called_once()

    with postgres_factory() as session:
        job = session.get(ResearchJob, job_id)

        assert job.status == "completed"
        assert job.attempt_count == 2
        assert job.execution_token != old_token
        assert job.finished_at is not None

        assert job.report == ("# Successfully recovered research")
