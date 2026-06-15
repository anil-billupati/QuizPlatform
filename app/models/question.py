from sqlalchemy import Column, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.db.base import Base


class DifficultyLevel(str):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    quiz_id = Column(Integer, ForeignKey("quizzes.id"), nullable=False)
    text = Column(Text, nullable=False)
    option_a = Column(String(length=255), nullable=False)
    option_b = Column(String(length=255), nullable=False)
    option_c = Column(String(length=255), nullable=False)
    option_d = Column(String(length=255), nullable=False)
    correct_option = Column(String(length=1), nullable=False)
    difficulty = Column(String(length=50), nullable=False, default=DifficultyLevel.EASY)

    quiz = relationship("Quiz", back_populates="questions")
    session_questions = relationship("SessionQuestion", back_populates="question", cascade="all, delete-orphan")
