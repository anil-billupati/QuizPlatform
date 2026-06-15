from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CorrectOption(str, Enum):
    A = "A"
    B = "B"
    C = "C"
    D = "D"


class QuestionBase(BaseModel):
    quiz_id: int
    text: str = Field(..., min_length=1)
    option_a: str = Field(..., min_length=1)
    option_b: str = Field(..., min_length=1)
    option_c: str = Field(..., min_length=1)
    option_d: str = Field(..., min_length=1)
    correct_option: CorrectOption
    difficulty: str = Field(...)

    @field_validator("difficulty")
    @classmethod
    def validate_difficulty(cls, value: str) -> str:
        allowed = {"easy", "medium", "hard"}
        if value.lower() not in allowed:
            raise ValueError("difficulty must be one of easy, medium, hard")
        return value.lower()


class QuestionCreate(QuestionBase):
    pass


class QuestionUpdate(BaseModel):
    text: Optional[str] = None
    option_a: Optional[str] = None
    option_b: Optional[str] = None
    option_c: Optional[str] = None
    option_d: Optional[str] = None
    correct_option: Optional[CorrectOption] = None
    difficulty: Optional[str] = None

    @field_validator("difficulty")
    @classmethod
    def validate_difficulty(cls, value: str) -> str:
        allowed = {"easy", "medium", "hard"}
        if value.lower() not in allowed:
            raise ValueError("difficulty must be one of easy, medium, hard")
        return value.lower()


class QuestionResponse(QuestionBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class QuestionBulkItem(BaseModel):
    text: str = Field(..., min_length=1)
    option_a: str = Field(..., min_length=1)
    option_b: str = Field(..., min_length=1)
    option_c: str = Field(..., min_length=1)
    option_d: str = Field(..., min_length=1)
    correct_option: CorrectOption
    difficulty: str = Field(...)

    @field_validator("difficulty")
    @classmethod
    def validate_difficulty(cls, value: str) -> str:
        allowed = {"easy", "medium", "hard"}
        if value.lower() not in allowed:
            raise ValueError("difficulty must be one of easy, medium, hard")
        return value.lower()


class BulkQuestionCreate(BaseModel):
    quiz_id: int
    questions: List[QuestionBulkItem] = Field(..., min_length=1)


class BulkQuestionResponse(BaseModel):
    created: int
    questions: List[QuestionResponse]
