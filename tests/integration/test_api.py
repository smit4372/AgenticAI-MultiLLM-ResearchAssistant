from datetime import UTC, datetime, timedelta
from unittest.mock import patch
from uuid import UUID, uuid4

import pytest
from celery.exceptions import SoftTimeLimitExceeded
from kombu.exceptions import OperationalError

from app.db.models import ResearchJob, User
from app.security.tokens import create_access_token
from app.workers.tasks import execute_research_job


@pytest.fixture
def deliver_tasks_locally(session_factory, monkeypatch):
    monkeypatch.setattr(
        "app.workers.tasks.get_session_factory",
        lambda: session_factory,
    )

    def deliver(args, **kwargs):
        execute_research_job.run(*args)

    with patch(
        "app.routers.jobs.execute_research_job.apply_async",
        side_effect=deliver,
    ) as mock_publish:
        yield mock_publish


def test_root(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["name"] == "AutoResearch"


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_create_job(client):
    response = client.post(
        "/api/v1/jobs",
        json={"question": "How does CRISPR work?"},
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"]
    assert data["question"] == "How does CRISPR work?"
    assert data["status"] == "pending"
    assert data["created_at"]
    assert data["updated_at"]


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"question": ""},
        {"question": "   "},
        {"question": "AI"},
        {"question": "x" * 2001},
        {"question": 12345},
        {"question": "Valid question?", "extra": True},
    ],
)
def test_invalid_job_request(client, payload):
    response = client.post("/api/v1/jobs", json=payload)

    assert response.status_code == 422


def test_empty_job_list(client):
    response = client.get("/api/v1/jobs")

    assert response.status_code == 200
    assert response.json() == []


def test_list_jobs(client):
    for question in ["Research question one?", "Research question two?"]:
        response = client.post(
            "/api/v1/jobs",
            json={"question": question},
        )

        assert response.status_code == 201

    response = client.get("/api/v1/jobs")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_existing_job(client):
    created = client.post(
        "/api/v1/jobs",
        json={"question": "Explain attention mechanisms."},
    ).json()

    response = client.get(f"/api/v1/jobs/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_job_not_found(client):
    response = client.get(f"/api/v1/jobs/{uuid4()}")

    assert response.status_code == 404


def test_invalid_job_id(client):
    response = client.get("/api/v1/jobs/invalid-id")

    assert response.status_code == 422


def test_report_not_ready(client):
    job = client.post(
        "/api/v1/jobs",
        json={"question": "Explain neural networks."},
    ).json()

    response = client.get(f"/api/v1/jobs/{job['id']}/report")

    assert response.status_code == 409


def test_report_job_not_found(client):
    response = client.get(f"/api/v1/jobs/{uuid4()}/report")

    assert response.status_code == 404


def test_job_persisted_in_database(client, session_factory):
    from uuid import UUID

    response = client.post(
        "/api/v1/jobs",
        json={"question": "Explain database transactions."},
    )

    assert response.status_code == 201

    job_id = UUID(response.json()["id"])

    with session_factory() as session:
        job = session.get(ResearchJob, job_id)

        assert job is not None
        assert job.question == "Explain database transactions."
        assert job.status == "pending"


def test_completed_report(client, session_factory):
    from uuid import UUID

    created = client.post(
        "/api/v1/jobs",
        json={"question": "Explain transformer attention."},
    ).json()

    with session_factory() as session:
        job = session.get(ResearchJob, UUID(created["id"]))
        job.status = "completed"
        job.report = "# Research Report\n\nAttention explanation."
        session.commit()

    response = client.get(f"/api/v1/jobs/{created['id']}/report")

    assert response.status_code == 200
    assert response.json() == {
        "job_id": created["id"],
        "report": "# Research Report\n\nAttention explanation.",
    }


def test_completed_job_without_report(client, session_factory):
    from uuid import UUID

    created = client.post(
        "/api/v1/jobs",
        json={"question": "Explain neural networks."},
    ).json()

    with session_factory() as session:
        job = session.get(ResearchJob, UUID(created["id"]))
        job.status = "completed"
        session.commit()

    response = client.get(f"/api/v1/jobs/{created['id']}/report")

    assert response.status_code == 404


def test_question_whitespace_normalized(client):
    response = client.post(
        "/api/v1/jobs",
        json={"question": "  Explain CRISPR technology.  "},
    )

    assert response.status_code == 201
    assert response.json()["question"] == "Explain CRISPR technology."


def test_jobs_have_unique_ids(client):
    payload = {"question": "Explain quantum computing."}

    first = client.post("/api/v1/jobs", json=payload).json()
    second = client.post("/api/v1/jobs", json=payload).json()

    assert first["id"] != second["id"]


def test_execute_job_success(client, session_factory, tmp_path, deliver_tasks_locally):
    created = client.post(
        "/api/v1/jobs",
        json={"question": "Explain transformer architecture."},
    ).json()

    report_path = tmp_path / "report.md"
    report_path.write_text(
        "# Research Report\n\nTransformer architecture.",
        encoding="utf-8",
    )

    with patch("app.services.research.Orchestrator") as mock_orch:
        mock_orch.return_value.run.return_value = str(report_path)

        response = client.post(f"/api/v1/jobs/{created['id']}/execute")

        mock_orch.return_value.run.assert_called_once_with(created["question"])

    assert response.status_code == 202
    job_response = client.get(f"/api/v1/jobs/{created['id']}")
    assert job_response.json()["status"] == "completed"

    report_response = client.get(f"/api/v1/jobs/{created['id']}/report")

    assert report_response.status_code == 200
    assert report_response.json()["report"] == report_path.read_text()

    with session_factory() as session:
        job = session.get(ResearchJob, UUID(created["id"]))

        assert job.status == "completed"
        assert job.report == report_path.read_text()
        assert job.error_message is None
        assert job.attempt_count == 1
        assert job.started_at is not None
        assert job.finished_at is not None
        assert job.execution_token is not None


def test_execute_job_failure(client, session_factory, deliver_tasks_locally):
    created = client.post(
        "/api/v1/jobs",
        json={"question": "Explain machine learning."},
    ).json()

    with patch("app.services.research.Orchestrator") as mock_orch:
        mock_orch.return_value.run.side_effect = RuntimeError("Simulated external API failure")

        response = client.post(f"/api/v1/jobs/{created['id']}/execute")

    assert response.status_code == 202
    job_response = client.get(f"/api/v1/jobs/{created['id']}")
    assert job_response.json()["status"] == "failed"

    with session_factory() as session:
        job = session.get(ResearchJob, UUID(created["id"]))

        assert job.status == "failed"
        assert job.report is None
        assert job.error_message == "Research execution failed"

    report_response = client.get(f"/api/v1/jobs/{created['id']}/report")

    assert report_response.status_code == 409


@pytest.mark.parametrize(
    "job_status",
    ["running", "completed", "failed"],
)
def test_execute_non_pending_job(client, session_factory, job_status):
    created = client.post(
        "/api/v1/jobs",
        json={"question": "Explain distributed systems."},
    ).json()

    with session_factory() as session:
        job = session.get(ResearchJob, UUID(created["id"]))
        job.status = job_status
        session.commit()

    with patch("app.routers.jobs.execute_research_job.apply_async") as mock_publish:
        response = client.post(f"/api/v1/jobs/{created['id']}/execute")

        assert response.status_code == 409
        mock_publish.assert_not_called()


def test_execute_unknown_job(client):
    with patch("app.routers.jobs.execute_research_job.apply_async") as mock_publish:
        response = client.post(f"/api/v1/jobs/{uuid4()}/execute")

        assert response.status_code == 404
        mock_publish.assert_not_called()


def test_execution_output_isolation(client, tmp_path, deliver_tasks_locally):
    payload = {"question": "Explain cloud computing."}

    first = client.post("/api/v1/jobs", json=payload).json()
    second = client.post("/api/v1/jobs", json=payload).json()

    report_path = tmp_path / "report.md"
    report_path.write_text("# Example report", encoding="utf-8")

    with patch("app.services.research.Orchestrator") as mock_orch:
        mock_orch.return_value.run.return_value = str(report_path)

        for job in [first, second]:
            response = client.post(f"/api/v1/jobs/{job['id']}/execute")
            assert response.status_code == 202

        first_dir = mock_orch.call_args_list[0].kwargs["output_dir"]
        second_dir = mock_orch.call_args_list[1].kwargs["output_dir"]

        assert first_dir != second_dir
        assert first_dir.parent.name == first["id"]
        assert second_dir.parent.name == second["id"]
        assert first_dir.name != second_dir.name


def test_running_state_during_execution(client, session_factory, tmp_path, deliver_tasks_locally):
    created = client.post(
        "/api/v1/jobs",
        json={"question": "Explain database isolation."},
    ).json()

    report_path = tmp_path / "report.md"
    report_path.write_text("# Research report", encoding="utf-8")

    def fake_run(question):
        with session_factory() as session:
            job = session.get(ResearchJob, UUID(created["id"]))
            assert job.status == "running"

        return str(report_path)

    with patch("app.services.research.Orchestrator") as mock_orch:
        mock_orch.return_value.run.side_effect = fake_run

        response = client.post(f"/api/v1/jobs/{created['id']}/execute")

    assert response.status_code == 202
    job_response = client.get(f"/api/v1/jobs/{created['id']}")
    assert job_response.json()["status"] == "completed"


def test_submit_job_asynchronously(client):
    created = client.post(
        "/api/v1/jobs",
        json={"question": "Explain asynchronous processing."},
    ).json()

    with (
        patch("app.routers.jobs.execute_research_job.apply_async") as mock_publish,
        patch("app.services.research.Orchestrator") as mock_orchestrator,
    ):
        response = client.post(f"/api/v1/jobs/{created['id']}/execute")

        mock_publish.assert_called_once_with(
            args=[created["id"]],
            retry=False,
        )

        mock_orchestrator.assert_not_called()

    assert response.status_code == 202
    assert response.json()["status"] == "pending"


def test_submit_job_broker_unavailable(client):
    created = client.post(
        "/api/v1/jobs",
        json={"question": "Explain message brokers."},
    ).json()

    with patch(
        "app.routers.jobs.execute_research_job.apply_async",
        side_effect=OperationalError("Redis unavailable"),
    ):
        response = client.post(f"/api/v1/jobs/{created['id']}/execute")

    assert response.status_code == 503

    assert response.json()["detail"] == (
        "Research queue temporarily unavailable; execution request saved"
    )

    job_response = client.get(f"/api/v1/jobs/{created['id']}")

    assert job_response.json()["status"] == "pending"


def test_submit_job_after_broker_failure(client):
    created = client.post(
        "/api/v1/jobs",
        json={"question": "Explain fault-tolerant systems."},
    ).json()

    endpoint = f"/api/v1/jobs/{created['id']}/execute"

    with patch(
        "app.routers.jobs.execute_research_job.apply_async",
        side_effect=[
            OperationalError("Broker unavailable"),
            None,
        ],
    ) as mock_publish:
        first = client.post(endpoint)
        second = client.post(endpoint)

    assert first.status_code == 503
    assert second.status_code == 202
    assert mock_publish.call_count == 2


def test_execute_job_timeout(
    client,
    session_factory,
    deliver_tasks_locally,
):
    created = client.post(
        "/api/v1/jobs",
        json={"question": "Explain execution timeouts."},
    ).json()

    with patch("app.services.research.Orchestrator") as mock_orch:
        mock_orch.return_value.run.side_effect = SoftTimeLimitExceeded()

        response = client.post(f"/api/v1/jobs/{created['id']}/execute")

    assert response.status_code == 202

    with session_factory() as session:
        job = session.get(
            ResearchJob,
            UUID(created["id"]),
        )

        assert job.status == "failed"
        assert job.report is None
        assert job.error_message == "Research execution timed out"
        assert job.attempt_count == 1
        assert job.finished_at is not None


def test_stale_execution_cannot_finalize(
    client,
    session_factory,
    deliver_tasks_locally,
    tmp_path,
):
    created = client.post(
        "/api/v1/jobs",
        json={"question": "Explain distributed execution ownership."},
    ).json()

    job_id = UUID(created["id"])
    replacement_token = uuid4()

    report_path = tmp_path / "report.md"
    report_path.write_text(
        "# Stale execution report",
        encoding="utf-8",
    )

    def fake_run(question):
        with session_factory() as session:
            job = session.get(ResearchJob, job_id)
            job.execution_token = replacement_token
            session.commit()

        return str(report_path)

    with patch("app.services.research.Orchestrator") as mock_orch:
        mock_orch.return_value.run.side_effect = fake_run

        response = client.post(f"/api/v1/jobs/{job_id}/execute")

    assert response.status_code == 202

    with session_factory() as session:
        job = session.get(ResearchJob, job_id)

        assert job.execution_token == replacement_token
        assert job.status == "running"
        assert job.report is None
        assert job.finished_at is None


@pytest.fixture
def test_user(session_factory, monkeypatch):
    monkeypatch.setenv(
        "JWT_SECRET_KEY",
        "a" * 64,
    )

    with session_factory() as session:
        user = User(
            email="test@example.com",
            password_hash="unused-test-hash",
        )

        session.add(user)
        session.commit()
        session.refresh(user)

        return user


@pytest.fixture
def client(anonymous_client, test_user):
    token = create_access_token(test_user.id)

    anonymous_client.headers.update(
        {
            "Authorization": f"Bearer {token}",
        }
    )

    return anonymous_client


@pytest.mark.parametrize(
    ("method", "endpoint"),
    [
        ("POST", "/api/v1/jobs"),
        ("GET", "/api/v1/jobs"),
        ("GET", f"/api/v1/jobs/{uuid4()}"),
        ("GET", f"/api/v1/jobs/{uuid4()}/report"),
        ("POST", f"/api/v1/jobs/{uuid4()}/execute"),
    ],
)
def test_jobs_require_authentication(
    anonymous_client,
    method,
    endpoint,
):
    response = anonymous_client.request(
        method,
        endpoint,
        json={"question": "Explain secure APIs."},
    )

    assert response.status_code == 401


@pytest.fixture
def second_user_headers(
    session_factory,
    test_user,
):
    with session_factory() as session:
        user = User(
            email="second@example.com",
            password_hash="unused-test-hash",
        )

        session.add(user)
        session.commit()
        session.refresh(user)

        token = create_access_token(user.id)

    return {"Authorization": f"Bearer {token}"}


def test_job_list_is_isolated(
    client,
    second_user_headers,
):
    first = client.post(
        "/api/v1/jobs",
        json={"question": "First user's research."},
    ).json()

    second = client.post(
        "/api/v1/jobs",
        json={"question": "Second user's research."},
        headers=second_user_headers,
    ).json()

    first_list = client.get("/api/v1/jobs").json()

    second_list = client.get(
        "/api/v1/jobs",
        headers=second_user_headers,
    ).json()

    assert [job["id"] for job in first_list] == [first["id"]]

    assert [job["id"] for job in second_list] == [second["id"]]


@pytest.mark.parametrize(
    ("method", "suffix"),
    [
        ("GET", ""),
        ("GET", "/report"),
        ("POST", "/execute"),
    ],
)
def test_cross_user_job_access_denied(
    client,
    second_user_headers,
    method,
    suffix,
):
    created = client.post(
        "/api/v1/jobs",
        json={"question": "Private research question."},
    ).json()

    with patch("app.routers.jobs.execute_research_job.apply_async") as mock_publish:
        response = client.request(
            method,
            f"/api/v1/jobs/{created['id']}{suffix}",
            headers=second_user_headers,
        )

        assert response.status_code == 404
        mock_publish.assert_not_called()


def test_ownerless_job_is_not_accessible(
    client,
    session_factory,
):
    with session_factory() as session:
        job = ResearchJob(
            question="Legacy research question.",
            user_id=None,
        )

        session.add(job)
        session.commit()
        session.refresh(job)

        job_id = job.id

    response = client.get(f"/api/v1/jobs/{job_id}")

    assert response.status_code == 404

    assert client.get("/api/v1/jobs").json() == []


def test_job_creation_rate_limited(
    client,
    mock_rate_limit_redis,
):
    mock_rate_limit_redis.eval.return_value = [21, 600]

    response = client.post(
        "/api/v1/jobs",
        json={"question": "Explain rate limiting."},
    )

    assert response.status_code == 429
    assert response.headers["Retry-After"] == "600"


def test_daily_research_quota(client):
    with patch("app.routers.jobs.execute_research_job.apply_async") as mock_publish:
        for number in range(6):
            created = client.post(
                "/api/v1/jobs",
                json={"question": (f"Research question number {number}.")},
            )

            assert created.status_code == 201

            job_id = created.json()["id"]

            response = client.post(f"/api/v1/jobs/{job_id}/execute")

            expected = 202 if number < 5 else 429

            assert response.status_code == expected

    assert mock_publish.call_count == 5


def test_duplicate_submission_does_not_consume_quota(
    client,
    session_factory,
):
    created = client.post(
        "/api/v1/jobs",
        json={"question": "Explain request idempotency."},
    ).json()

    job_id = UUID(created["id"])
    endpoint = f"/api/v1/jobs/{job_id}/execute"

    with patch("app.routers.jobs.execute_research_job.apply_async"):
        first = client.post(endpoint)

        assert first.status_code == 202

        with session_factory() as session:
            job = session.get(ResearchJob, job_id)
            original_submission = job.submitted_at

        second = client.post(endpoint)

        assert second.status_code == 202

        with session_factory() as session:
            job = session.get(ResearchJob, job_id)

            assert job.submitted_at is not None
            assert job.submitted_at == original_submission


def test_previous_day_submissions_do_not_count(
    client,
    session_factory,
):
    yesterday = datetime.now(UTC) - timedelta(days=1)

    with patch("app.routers.jobs.execute_research_job.apply_async"):
        for number in range(5):
            created = client.post(
                "/api/v1/jobs",
                json={"question": (f"Previous research question {number}.")},
            ).json()

            with session_factory() as session:
                job = session.get(
                    ResearchJob,
                    UUID(created["id"]),
                )

                job.submitted_at = yesterday
                job.status = "completed"

                session.commit()

        created = client.post(
            "/api/v1/jobs",
            json={"question": "Today's research question."},
        ).json()

        response = client.post(f"/api/v1/jobs/{created['id']}/execute")

        assert response.status_code == 202


def test_daily_quota_isolated_by_user(
    client,
    second_user_headers,
):
    with patch("app.routers.jobs.execute_research_job.apply_async"):
        for number in range(5):
            created = client.post(
                "/api/v1/jobs",
                json={"question": (f"First user research {number}.")},
            ).json()

            response = client.post(f"/api/v1/jobs/{created['id']}/execute")

            assert response.status_code == 202

        second_job = client.post(
            "/api/v1/jobs",
            json={"question": "Second user research."},
            headers=second_user_headers,
        ).json()

        response = client.post(
            f"/api/v1/jobs/{second_job['id']}/execute",
            headers=second_user_headers,
        )

        assert response.status_code == 202
