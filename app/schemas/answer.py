from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class AnswerSubmit(BaseModel):
    session_question_id: int
    selected_option: str = Field(pattern="^[ABCD]$")


class AnswerResponse(BaseModel):
    id: int
    session_id: int
    question_id: int
    selected_option: str
    correct: bool
    time_taken: int
    answered_at: datetime

    model_config = ConfigDict(from_attributes=True)
