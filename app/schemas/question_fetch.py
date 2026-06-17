from pydantic import BaseModel, ConfigDict


class QuestionWithoutAnswer(BaseModel):
    id: int
    text: str
    option_a: str
    option_b: str
    option_c: str
    option_d: str
    difficulty: str

    model_config = ConfigDict(from_attributes=True)


class QuestionFetchResponse(BaseModel):
    session_question_id: int
    question: QuestionWithoutAnswer
    time_remaining_seconds: int
    question_number: int
