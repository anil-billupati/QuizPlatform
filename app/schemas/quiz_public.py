from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, model_validator


class QuizListResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    active: bool
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    max_participants: Optional[int] = None
    status: Optional[str] = None

    @model_validator(mode="after")
    def compute_status(self) -> "QuizListResponse":
        now = datetime.utcnow()
        if not self.start_time or not self.end_time:
            self.status = "UNSCHEDULED"
        elif now < self.start_time:
            self.status = "UPCOMING"
        elif self.start_time <= now <= self.end_time:
            self.status = "ACTIVE"
        else:
            self.status = "ENDED"
        return self

    model_config = ConfigDict(from_attributes=True)


class QuizDetailResponse(QuizListResponse):
    created_by_id: Optional[int]
