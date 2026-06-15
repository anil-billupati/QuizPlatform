from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class QuizSessionStart(BaseModel):
    session_id: int
    quiz_id: int
    started_at: datetime
    completed: bool


class QuizSessionResponse(BaseModel):
    id: int
    quiz_id: int
    user_id: int
    started_at: datetime
    completed: bool

    model_config = ConfigDict(from_attributes=True)
