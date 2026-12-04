from datetime import datetime
from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints


class JobStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class JobCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=5,
            max_length=2000,
        ),
    ]


class JobResponse(BaseModel):
    id: UUID
    question: str
    status: JobStatus
    created_at: datetime
    updated_at: datetime


class ReportResponse(BaseModel):
    job_id: UUID
    report: str
