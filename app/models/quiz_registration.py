from datetime import datetime
import enum

from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import relationship

from app.db.base import Base


class RegistrationStatus(str, enum.Enum):
    REGISTERED = "REGISTERED"
    WAITLISTED = "WAITLISTED"
    REJECTED = "REJECTED"


class QuizRegistration(Base):
    __tablename__ = "quiz_registrations"

    id = Column(Integer, primary_key=True, index=True)
    quiz_id = Column(Integer, ForeignKey("quizzes.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    registered_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    status = Column(String(20), nullable=False, default=RegistrationStatus.REGISTERED.value)

    quiz = relationship("Quiz", back_populates="registrations")
    user = relationship("User")

    __table_args__ = (
        Index("ix_quiz_registrations_quiz_user", "quiz_id", "user_id"),
        Index("ix_quiz_registrations_quiz_status", "quiz_id", "status"),
    )
