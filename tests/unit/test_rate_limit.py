from unittest.mock import patch

import pytest
from fastapi import HTTPException
from redis.exceptions import ConnectionError

from app.security.rate_limit import check_rate_limit


@patch("app.security.rate_limit.get_redis_client")
def test_request_within_limit(mock_client):
    mock_client.return_value.eval.return_value = [1, 60]

    check_rate_limit(
        scope="login",
        identifier="test-ip",
        limit=10,
        window_seconds=60,
    )

    mock_client.return_value.eval.assert_called_once()


@patch("app.security.rate_limit.get_redis_client")
def test_request_at_limit(mock_client):
    mock_client.return_value.eval.return_value = [10, 30]

    check_rate_limit(
        scope="login",
        identifier="test-ip",
        limit=10,
        window_seconds=60,
    )


@patch("app.security.rate_limit.get_redis_client")
def test_request_exceeds_limit(mock_client):
    mock_client.return_value.eval.return_value = [11, 42]

    with pytest.raises(HTTPException) as exc:
        check_rate_limit(
            scope="login",
            identifier="test-ip",
            limit=10,
            window_seconds=60,
        )

    assert exc.value.status_code == 429
    assert exc.value.headers["Retry-After"] == "42"


@patch("app.security.rate_limit.get_redis_client")
def test_redis_unavailable(mock_client):
    mock_client.return_value.eval.side_effect = ConnectionError("Redis unavailable")

    with pytest.raises(HTTPException) as exc:
        check_rate_limit(
            scope="login",
            identifier="test-ip",
            limit=10,
            window_seconds=60,
        )

    assert exc.value.status_code == 503
