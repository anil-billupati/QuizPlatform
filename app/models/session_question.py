from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.db.base import Base


class SessionQuestion(Base):
    __tablename__ = "session_questions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("quiz_sessions.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    shown_at = Column(DateTime, nullable=True, default=None)
    answered_at = Column(DateTime, nullable=True)
    status = Column(String(length=50), nullable=False, default="pending")
    question_deadline = Column(DateTime, nullable=True)

    session = relationship("QuizSession", back_populates="session_questions")
    question = relationship("Question", back_populates="session_questions")
