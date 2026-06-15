from pydantic import BaseModel, ConfigDict, Field
from typing import Optional


class QuizListResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    active: bool

    model_config = ConfigDict(from_attributes=True)


class QuizDetailResponse(QuizListResponse):
    created_by_id: Optional[int]
