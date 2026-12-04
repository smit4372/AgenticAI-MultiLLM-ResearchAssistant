from unittest.mock import patch
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.models import ResearchJob
from app.db.session import get_db
from app.main import app


@pytest.fixture
def session_factory(tmp_path):
    database_path = tmp_path / "test.db"

    engine = create_engine(
        f"sqlite:///{database_path}",
        connect_args={"check_same_thread": False},
    )

    ResearchJob.metadata.create_all(engine)

    factory = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    try:
        yield factory
    finally:
        engine.dispose()


@pytest.fixture
def client(session_factory):
    def override_get_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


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


def test_execute_job_success(client, session_factory, tmp_path):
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

    assert response.status_code == 200
    assert response.json()["status"] == "completed"

    report_response = client.get(f"/api/v1/jobs/{created['id']}/report")

    assert report_response.status_code == 200
    assert report_response.json()["report"] == report_path.read_text()

    with session_factory() as session:
        job = session.get(ResearchJob, UUID(created["id"]))

        assert job.status == "completed"
        assert job.report == report_path.read_text()
        assert job.error_message is None


def test_execute_job_failure(client, session_factory):
    created = client.post(
        "/api/v1/jobs",
        json={"question": "Explain machine learning."},
    ).json()

    with patch("app.services.research.Orchestrator") as mock_orch:
        mock_orch.return_value.run.side_effect = RuntimeError("Simulated external API failure")

        response = client.post(f"/api/v1/jobs/{created['id']}/execute")

    assert response.status_code == 200
    assert response.json()["status"] == "failed"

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

    with patch("app.services.research.Orchestrator") as mock_orch:
        response = client.post(f"/api/v1/jobs/{created['id']}/execute")

        assert response.status_code == 409
        mock_orch.assert_not_called()


def test_execute_unknown_job(client):
    with patch("app.services.research.Orchestrator") as mock_orch:
        response = client.post(f"/api/v1/jobs/{uuid4()}/execute")

        assert response.status_code == 404
        mock_orch.assert_not_called()


def test_execution_output_isolation(client, tmp_path):
    payload = {"question": "Explain cloud computing."}

    first = client.post("/api/v1/jobs", json=payload).json()
    second = client.post("/api/v1/jobs", json=payload).json()

    report_path = tmp_path / "report.md"
    report_path.write_text("# Example report", encoding="utf-8")

    with patch("app.services.research.Orchestrator") as mock_orch:
        mock_orch.return_value.run.return_value = str(report_path)

        for job in [first, second]:
            response = client.post(f"/api/v1/jobs/{job['id']}/execute")
            assert response.status_code == 200

        first_dir = mock_orch.call_args_list[0].kwargs["output_dir"]
        second_dir = mock_orch.call_args_list[1].kwargs["output_dir"]

        assert first_dir != second_dir
        assert first_dir.name == first["id"]
        assert second_dir.name == second["id"]


def test_running_state_during_execution(client, session_factory, tmp_path):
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

    assert response.status_code == 200
    assert response.json()["status"] == "completed"
