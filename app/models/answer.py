from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.db.base import Base


class Answer(Base):
    __tablename__ = "answers"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("quiz_sessions.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    selected_option = Column(String(length=1), nullable=False)
    correct = Column(Boolean, nullable=False)
    time_taken = Column(Integer, nullable=False)
    answered_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    session = relationship("QuizSession", back_populates="answers")
