from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.db.base import Base


class Quiz(Base):
    __tablename__ = "quizzes"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(length=255), nullable=False)
    description = Column(Text, nullable=True)
    active = Column(Boolean, nullable=False, default=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    start_time = Column(DateTime, nullable=True)
    end_time = Column(DateTime, nullable=True)
    max_participants = Column(Integer, nullable=True)

    created_by = relationship("User", back_populates="quizzes", foreign_keys=[created_by_id])
    questions = relationship("Question", back_populates="quiz", cascade="all, delete-orphan")
    sessions = relationship("QuizSession", back_populates="quiz", cascade="all, delete-orphan")
    registrations = relationship("QuizRegistration", back_populates="quiz", cascade="all, delete-orphan")
