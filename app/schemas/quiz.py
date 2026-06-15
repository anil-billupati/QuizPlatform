from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class QuizBase(BaseModel):
    title: str = Field(..., max_length=255)
    description: Optional[str] = None
    active: Optional[bool] = False


class QuizCreate(QuizBase):
    pass


class QuizUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    active: Optional[bool] = None


class QuizResponse(QuizBase):
    id: int
    created_by_id: Optional[int]

    model_config = ConfigDict(from_attributes=True)


class QuizListResponse(BaseModel):
    quizzes: List[QuizResponse]
    message: Optional[str] = None
