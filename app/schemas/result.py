from datetime import datetime
from pydantic import BaseModel, ConfigDict


class ResultResponse(BaseModel):
    id: int
    session_id: int
    total_questions: int
    correct_answers: int
    wrong_answers: int
    not_attempted: int
    score: float
    percentage: float
    completed_at: datetime

    model_config = ConfigDict(from_attributes=True)
