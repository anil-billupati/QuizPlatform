from datetime import datetime

from pydantic import BaseModel, ConfigDict


class QuizRegistrationResponse(BaseModel):
    id: int
    quiz_id: int
    user_id: int
    registered_at: datetime
    status: str

    model_config = ConfigDict(from_attributes=True)
