from datetime import datetime
from pydantic import BaseModel, ConfigDict
from typing import Optional


class LeaderboardEntry(BaseModel):
    rank: int
    user_email: str
    score: float
    percentage: float
    time_taken: int  # in seconds
    completed_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LeaderboardResponse(BaseModel):
    quiz_id: int
    quiz_title: str
    entries: list[LeaderboardEntry]
