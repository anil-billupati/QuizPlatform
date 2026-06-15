from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import desc

from app.db.session import get_db
from app.models.quiz import Quiz
from app.models.result import Result
from app.models.quiz_session import QuizSession
from app.models.user import User
from app.schemas.leaderboard import LeaderboardResponse, LeaderboardEntry

router = APIRouter(prefix="/leaderboard", tags=["leaderboard"])


@router.get("/{quiz_id}", response_model=LeaderboardResponse)
async def get_leaderboard(
    quiz_id: int,
    db: AsyncSession = Depends(get_db),
):
    # Check if quiz exists
    result = await db.execute(select(Quiz).filter(Quiz.id == quiz_id))
    quiz = result.scalar_one_or_none()
    if quiz is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found")

    # Get all completed results for this quiz, ordered by score DESC, completion_time ASC
    query = (
        select(Result, QuizSession, User)
        .join(QuizSession, Result.session_id == QuizSession.id)
        .join(User, QuizSession.user_id == User.id)
        .filter(QuizSession.quiz_id == quiz_id, QuizSession.completed == True)
        .order_by(desc(Result.score), (Result.completed_at - QuizSession.started_at))
    )

    result_set = await db.execute(query)
    results = result_set.all()

    # Build leaderboard entries
    entries = []
    for rank, (res, session, user) in enumerate(results, 1):
        time_taken = int((res.completed_at - session.started_at).total_seconds())
        entry = LeaderboardEntry(
            rank=rank,
            user_email=user.email,
            score=res.score,
            percentage=res.percentage,
            time_taken=time_taken,
            completed_at=res.completed_at,
        )
        entries.append(entry)

    return LeaderboardResponse(
        quiz_id=quiz_id,
        quiz_title=quiz.title,
        entries=entries,
    )
