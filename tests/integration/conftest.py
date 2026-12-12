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
def anonymous_client(session_factory):
    def override_get_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def mock_rate_limit_redis(monkeypatch):
    from unittest.mock import MagicMock

    mock_redis = MagicMock()
    mock_redis.eval.return_value = [1, 60]

    monkeypatch.setattr(
        "app.security.rate_limit.get_redis_client",
        lambda: mock_redis,
    )

    return mock_redis
