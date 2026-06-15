from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer
from sqlalchemy.orm import relationship

from app.db.base import Base


class Result(Base):
    __tablename__ = "results"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("quiz_sessions.id"), nullable=False, unique=True)
    total_questions = Column(Integer, nullable=False)
    correct_answers = Column(Integer, nullable=False)
    wrong_answers = Column(Integer, nullable=False)
    not_attempted = Column(Integer, nullable=False)
    score = Column(Float, nullable=False)
    percentage = Column(Float, nullable=False)
    completed_at = Column(DateTime, nullable=False)

    session = relationship("QuizSession", back_populates="result")
