from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.models import ResearchJob, User
from app.services.recovery import (
    MAX_EXECUTION_ATTEMPTS,
    RecoveryService,
)


@pytest.fixture
def db(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'recovery.db'}")

    ResearchJob.metadata.create_all(engine)

    factory = sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    try:
        with factory() as session:
            yield session
    finally:
        engine.dispose()


def make_job(db, **kwargs):
    user = User(
        email=f"{uuid4()}@example.com",
        password_hash="unused-test-hash",
    )

    db.add(user)
    db.flush()

    kwargs.setdefault("user_id", user.id)

    job = ResearchJob(
        question="Explain reliable distributed systems.",
        **kwargs,
    )

    db.add(job)
    db.commit()
    db.refresh(job)

    return job


def test_execution_request_is_persisted(db):
    job = make_job(db)

    assert RecoveryService(db).request_execution(
        job.id,
        job.user_id,
    )

    db.refresh(job)

    assert job.queued_at is not None
    assert job.status == "pending"


def test_unsubmitted_job_is_not_dispatched(db):
    job = make_job(
        db,
        updated_at=datetime.now(UTC) - timedelta(minutes=10),
    )

    candidates = RecoveryService(db).claim_dispatch_candidates()

    assert job.id not in candidates


def test_pending_job_can_be_redispatched(db):
    old = datetime.now(UTC) - timedelta(minutes=10)

    job = make_job(
        db,
        queued_at=old,
        updated_at=old,
    )

    candidates = RecoveryService(db).claim_dispatch_candidates()

    assert candidates == [job.id]


def test_redispatch_is_throttled(db):
    old = datetime.now(UTC) - timedelta(minutes=10)

    job = make_job(
        db,
        queued_at=old,
        updated_at=old,
    )

    service = RecoveryService(db)

    assert service.claim_dispatch_candidates() == [job.id]
    assert service.claim_dispatch_candidates() == []


def test_stale_job_is_recovered(db):
    job = make_job(
        db,
        status="running",
        attempt_count=1,
        execution_token=uuid4(),
        started_at=datetime.now(UTC) - timedelta(minutes=10),
    )

    service = RecoveryService(db)

    assert service.recover_stale_jobs() == 1

    db.refresh(job)

    assert job.status == "pending"
    assert job.execution_token is None
    assert job.started_at is None
    assert job.queued_at is not None
    assert job.attempt_count == 1
    assert service.claim_dispatch_candidates() == [job.id]


def test_active_job_is_not_recovered(db):
    token = uuid4()

    job = make_job(
        db,
        status="running",
        attempt_count=1,
        execution_token=token,
        started_at=datetime.now(UTC),
    )

    assert RecoveryService(db).recover_stale_jobs() == 0

    db.refresh(job)

    assert job.status == "running"
    assert job.execution_token == token


def test_exhausted_job_becomes_failed(db):
    job = make_job(
        db,
        status="running",
        attempt_count=MAX_EXECUTION_ATTEMPTS,
        execution_token=uuid4(),
        started_at=datetime.now(UTC) - timedelta(minutes=10),
    )

    assert RecoveryService(db).recover_stale_jobs() == 1

    db.refresh(job)

    assert job.status == "failed"
    assert job.execution_token is None
    assert job.finished_at is not None
    assert job.error_message == "Execution attempts exhausted"


@pytest.mark.parametrize("status", ["completed", "failed"])
def test_terminal_jobs_are_not_recovered(db, status):
    old = datetime.now(UTC) - timedelta(minutes=10)

    job = make_job(
        db,
        status=status,
        started_at=old,
        queued_at=old,
        updated_at=old,
    )

    service = RecoveryService(db)

    assert service.recover_stale_jobs() == 0
    assert service.claim_dispatch_candidates() == []

    db.refresh(job)

    assert job.status == status
