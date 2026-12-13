from unittest.mock import patch
from uuid import uuid4

import pytest
from kombu.exceptions import OperationalError

from app.services.research import (
    JobNotFoundError,
    JobStateError,
)
from app.workers.tasks import execute_research_job, recover_research_jobs


class TestResearchWorker:
    @patch("app.workers.tasks.ResearchService")
    @patch("app.workers.tasks.get_session_factory")
    def test_worker_executes_job(self, mock_factory, mock_service):
        job_id = uuid4()

        session = mock_factory.return_value.return_value.__enter__.return_value

        mock_service.return_value.execute.return_value.status = "completed"

        execute_research_job.run(str(job_id))

        mock_service.assert_called_once_with(session)

        mock_service.return_value.execute.assert_called_once_with(job_id)

    @pytest.mark.parametrize(
        "error",
        [JobNotFoundError, JobStateError],
    )
    @patch("app.workers.tasks.ResearchService")
    @patch("app.workers.tasks.get_session_factory")
    def test_worker_skips_unavailable_job(self, mock_factory, mock_service, error):
        job_id = uuid4()

        mock_service.return_value.execute.side_effect = error("Job unavailable")

        execute_research_job.run(str(job_id))

        mock_service.return_value.execute.assert_called_once_with(job_id)

    @patch("app.workers.tasks.get_session_factory")
    def test_invalid_job_uuid(self, mock_factory):
        with pytest.raises(ValueError):
            execute_research_job.run("invalid-uuid")

        mock_factory.assert_not_called()


@patch("app.workers.tasks.execute_research_job.apply_async")
@patch("app.workers.tasks.RecoveryService")
@patch("app.workers.tasks.get_session_factory")
def test_recovery_worker_redispatches_jobs(
    mock_factory,
    mock_service,
    mock_publish,
):
    job_id = uuid4()

    service = mock_service.return_value
    service.recover_stale_jobs.return_value = 1
    service.claim_dispatch_candidates.return_value = [job_id]

    recover_research_jobs.run()

    service.recover_stale_jobs.assert_called_once()
    service.claim_dispatch_candidates.assert_called_once()

    mock_publish.assert_called_once_with(
        args=[str(job_id)],
        retry=False,
    )


@patch("app.workers.tasks.execute_research_job.apply_async")
@patch("app.workers.tasks.RecoveryService")
@patch("app.workers.tasks.get_session_factory")
def test_recovery_worker_handles_broker_failure(
    mock_factory,
    mock_service,
    mock_publish,
):
    service = mock_service.return_value

    service.recover_stale_jobs.return_value = 0
    service.claim_dispatch_candidates.return_value = [
        uuid4(),
        uuid4(),
    ]

    mock_publish.side_effect = [
        OperationalError("Redis unavailable"),
        None,
    ]

    recover_research_jobs.run()

    assert mock_publish.call_count == 2
