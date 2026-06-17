from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class QuizStatus(str, Enum):
    UPCOMING = "UPCOMING"
    ACTIVE = "ACTIVE"
    ENDED = "ENDED"
    UNSCHEDULED = "UNSCHEDULED"


def _to_naive_utc(v: Optional[datetime]) -> Optional[datetime]:
    """Strip timezone info, keeping the UTC wall-clock value as naive."""
    if v is not None and v.tzinfo is not None:
        return v.replace(tzinfo=None)
    return v


class QuizBase(BaseModel):
    title: str = Field(..., max_length=255)
    description: Optional[str] = None
    active: Optional[bool] = False
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    max_participants: Optional[int] = None

    @field_validator("start_time", "end_time", mode="after")
    @classmethod
    def normalize_datetime(cls, v: Optional[datetime]) -> Optional[datetime]:
        return _to_naive_utc(v)


class QuizCreate(QuizBase):
    @model_validator(mode="after")
    def validate_times(self) -> "QuizCreate":
        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                raise ValueError("end_time must be after start_time")
        return self


class QuizUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    active: Optional[bool] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    max_participants: Optional[int] = None

    @field_validator("start_time", "end_time", mode="after")
    @classmethod
    def normalize_datetime(cls, v: Optional[datetime]) -> Optional[datetime]:
        return _to_naive_utc(v)

    @model_validator(mode="after")
    def validate_times(self) -> "QuizUpdate":
        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                raise ValueError("end_time must be after start_time")
        return self


class QuizResponse(QuizBase):
    id: int
    created_by_id: Optional[int]
    status: Optional[str] = None

    @model_validator(mode="after")
    def compute_status(self) -> "QuizResponse":
        now = datetime.utcnow()
        if not self.start_time or not self.end_time:
            self.status = QuizStatus.UNSCHEDULED.value
        elif now < self.start_time:
            self.status = QuizStatus.UPCOMING.value
        elif self.start_time <= now <= self.end_time:
            self.status = QuizStatus.ACTIVE.value
        else:
            self.status = QuizStatus.ENDED.value
        return self

    model_config = ConfigDict(from_attributes=True)


class QuizListResponse(BaseModel):
    quizzes: List[QuizResponse]
    message: Optional[str] = None
