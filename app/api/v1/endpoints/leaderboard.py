from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import case, desc, func

from app.db.session import get_db
from app.models.answer import Answer
from app.models.question import Question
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

    # Subquery: sum difficulty weights for correctly answered questions per session
    # hard=3, medium=2, easy=1 — used as tiebreaker when scores are equal
    difficulty_score_subquery = (
        select(
            Answer.session_id,
            func.coalesce(
                func.sum(
                    case(
                        (Question.difficulty == "hard", 3),
                        (Question.difficulty == "medium", 2),
                        else_=1,
                    )
                ),
                0,
            ).label("difficulty_score"),
        )
        .join(Question, Answer.question_id == Question.id)
        .filter(Answer.correct == True)
        .group_by(Answer.session_id)
        .subquery()
    )

    # Get all completed results ordered by: score DESC → difficulty score DESC → time taken ASC
    query = (
        select(Result, QuizSession, User, difficulty_score_subquery.c.difficulty_score)
        .join(QuizSession, Result.session_id == QuizSession.id)
        .join(User, QuizSession.user_id == User.id)
        .outerjoin(difficulty_score_subquery, difficulty_score_subquery.c.session_id == QuizSession.id)
        .filter(QuizSession.quiz_id == quiz_id, QuizSession.completed == True)
        .order_by(
            desc(Result.score),
            desc(func.coalesce(difficulty_score_subquery.c.difficulty_score, 0)),
            (Result.completed_at - QuizSession.started_at),
        )
    )

    result_set = await db.execute(query)
    results = result_set.all()

    # Build leaderboard entries
    entries = []
    for rank, (res, session, user, _difficulty_score) in enumerate(results, 1):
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
