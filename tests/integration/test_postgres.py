import os
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import patch

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.db.models import ResearchJob
from app.schemas import JobCreate
from app.services.jobs import JobService
from app.services.research import JobStateError, ResearchService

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

    def create(question):
        with postgres_factory() as session:
            job = JobService(session).create_job(JobCreate(question=question))

        created_ids.append(job.id)
        return job.id

    yield create

    with postgres_factory() as session:
        for job_id in created_ids:
            job = session.get(ResearchJob, job_id)

            if job is not None:
                session.delete(job)

        session.commit()


def test_postgres_job_persistence(postgres_factory, create_job):
    job_id = create_job("Explain PostgreSQL transactions.")

    with postgres_factory() as session:
        job = JobService(session).get_job(job_id)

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
