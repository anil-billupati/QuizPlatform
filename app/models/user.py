from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship

from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    role = Column(String, nullable=False, default="PARTICIPANT")

    quizzes = relationship("Quiz", back_populates="created_by")
    sessions = relationship("QuizSession", back_populates="user", cascade="all, delete-orphan")
