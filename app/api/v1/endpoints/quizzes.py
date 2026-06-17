from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.db.session import get_db
from app.models.quiz import Quiz
from app.schemas.quiz_public import QuizDetailResponse, QuizListResponse

router = APIRouter(prefix="/quizzes", tags=["quizzes"])


def _compute_status(quiz: Quiz, now: datetime) -> str:
    if not quiz.start_time or not quiz.end_time:
        return "UNSCHEDULED"
    if now < quiz.start_time:
        return "UPCOMING"
    if quiz.start_time <= now <= quiz.end_time:
        return "ACTIVE"
    return "ENDED"


@router.get("/upcoming", response_model=list[QuizListResponse])
async def list_upcoming_quizzes(db: AsyncSession = Depends(get_db)):
    now = datetime.utcnow()
    result = await db.execute(
        select(Quiz).filter(Quiz.active == True, Quiz.start_time > now)
    )
    return result.scalars().all()


@router.get("/", response_model=list[QuizListResponse])
async def list_quizzes(
    status: Optional[str] = Query(None, description="Filter by status: UPCOMING, ACTIVE, ENDED, UNSCHEDULED"),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Quiz).filter(Quiz.active == True))
    quizzes = result.scalars().all()

    if not status:
        return quizzes

    now = datetime.utcnow()
    requested = status.upper()
    return [q for q in quizzes if _compute_status(q, now) == requested]


@router.get("/{quiz_id}", response_model=QuizDetailResponse)
async def get_quiz(quiz_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Quiz).filter(Quiz.id == quiz_id, Quiz.active == True))
    quiz = result.scalar_one_or_none()
    if quiz is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found")
    return quiz
