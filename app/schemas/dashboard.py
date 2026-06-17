from pydantic import BaseModel


class AdminDashboardMetrics(BaseModel):
    total_users: int
    total_quizzes: int
    total_questions: int
    active_sessions: int
    completed_sessions: int
    total_registrations: int
    upcoming_quiz_count: int
    ended_quiz_count: int
