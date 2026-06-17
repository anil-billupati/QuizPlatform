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
    rank: Optional[int]


class RegisteredUpcomingQuiz(BaseModel):
    quiz_id: int
    title: str
    description: Optional[str]
    start_time: Optional[datetime]
    end_time: Optional[datetime]
    max_participants: Optional[int]
    registered_at: datetime


class ParticipantDashboard(BaseModel):
    email: str
    total_attempts: int
    active_quiz: Optional[dict]
    previous_attempts: list[ParticipantAttempt]
    average_score: float
    registered_upcoming_quizzes: list[RegisteredUpcomingQuiz]
