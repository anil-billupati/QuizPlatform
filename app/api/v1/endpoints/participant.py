from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import desc, func

from app.core.security import get_current_participant_user, get_current_user
from app.db.session import get_db
from app.models.quiz import Quiz
from app.models.quiz_session import QuizSession
from app.models.result import Result
from app.schemas.auth import UserResponse
from app.schemas.participant_dashboard import ParticipantDashboard, ParticipantAttempt

router = APIRouter(prefix="/participant", tags=["participant"])


@router.get("/status", response_model=UserResponse)
async def participant_status(current_user=Depends(get_current_participant_user)):
    return current_user


@router.get("/dashboard")
async def get_participant_dashboard(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    # Get all completed sessions for this user
    result = await db.execute(
        select(QuizSession, Quiz, Result)
        .join(Quiz, QuizSession.quiz_id == Quiz.id)
        .outerjoin(Result, QuizSession.id == Result.session_id)
        .filter(QuizSession.user_id == current_user.id, QuizSession.completed == True)
        .order_by(desc(Result.completed_at) if Result.completed_at else desc(QuizSession.started_at))
    )
    completed_results = result.all()

    # Get active session if any
    result = await db.execute(
        select(QuizSession).filter(
            QuizSession.user_id == current_user.id,
            QuizSession.completed == False
        )
    )
    active_session = result.scalar_one_or_none()

    # Build previous attempts with rankings
    previous_attempts = []
    total_score = 0
    attempt_count = 0

    for session, quiz, quiz_result in completed_results:
        if quiz_result:
            # Get user's rank in this quiz's leaderboard
            rank_result = await db.execute(
                select(func.count(Result.id) + 1).filter(
                    Result.score > quiz_result.score,
                    Result.session_id.in_(
                        select(QuizSession.id).filter(QuizSession.quiz_id == quiz.id)
                    )
                )
            )
            rank = rank_result.scalar() or 1

            attempt = ParticipantAttempt(
                session_id=session.id,
                quiz_id=quiz.id,
                quiz_title=quiz.title,
                score=quiz_result.score,
                percentage=quiz_result.percentage,
                completed_at=quiz_result.completed_at,
                rank=rank,
            )
            previous_attempts.append(attempt)
            total_score += quiz_result.score
            attempt_count += 1

    average_score = (total_score / attempt_count) if attempt_count > 0 else 0

    active_quiz_data = None
    if active_session:
        active_quiz_data = {
            "session_id": active_session.id,
            "quiz_id": active_session.quiz_id,
            "started_at": active_session.started_at,
        }

    return ParticipantDashboard(
        email=current_user.email,
        total_attempts=attempt_count,
        active_quiz=active_quiz_data,
        previous_attempts=previous_attempts,
        average_score=average_score,
    )
