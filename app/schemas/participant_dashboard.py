from datetime import datetime
from pydantic import BaseModel
from typing import Optional


class ParticipantAttempt(BaseModel):
    session_id: int
    quiz_id: int
    quiz_title: str
    score: float
    percentage: float
    completed_at: datetime
    rank: Optional[int]  # User's rank in leaderboard for this quiz


class ParticipantDashboard(BaseModel):
    email: str
    total_attempts: int
    active_quiz: Optional[dict]  # Current active quiz if any
    previous_attempts: list[ParticipantAttempt]
    average_score: float
