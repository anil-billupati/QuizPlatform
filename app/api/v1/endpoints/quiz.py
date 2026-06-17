import random
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.security import get_current_participant_user, get_current_user, get_optional_user
from app.core.timer import (
    get_remaining_time,
    get_remaining_time_from_deadline,
    get_time_taken,
    is_deadline_passed,
    is_question_timeout,
)
from app.db.session import get_db
from app.models.answer import Answer
from app.models.question import Question
from app.models.quiz import Quiz
from app.models.quiz_registration import QuizRegistration
from app.models.quiz_session import QuizSession
from app.models.result import Result
from app.models.session_question import SessionQuestion
from app.schemas.answer import AnswerResponse, AnswerSubmit
from app.schemas.question_fetch import QuestionFetchResponse
from app.schemas.registration import QuizRegistrationResponse
from app.schemas.result import ResultResponse
from app.schemas.session import QuizSessionResponse

router = APIRouter(prefix="/quiz", tags=["quiz"])


@router.get("/sessions/{quiz_id}", response_model=List[QuizSessionResponse])
async def get_sessions_by_quiz(
    quiz_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_optional_user),
):
    result = await db.execute(select(Quiz).filter(Quiz.id == quiz_id))
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found")

    query = select(QuizSession).filter(QuizSession.quiz_id == quiz_id)
    if current_user is not None:
        query = query.filter(QuizSession.user_id == current_user.id)

    result = await db.execute(query)
    sessions = result.scalars().all()

    if not sessions:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No sessions found for this quiz" if current_user is None else "No sessions found for your account on this quiz",
        )

    return sessions


@router.post("/register/{quiz_id}", response_model=QuizRegistrationResponse, status_code=status.HTTP_201_CREATED)
async def register_for_quiz(
    quiz_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_participant_user),
):
    # Lock the quiz row to prevent concurrent registration race conditions
    result = await db.execute(
        select(Quiz).filter(Quiz.id == quiz_id).with_for_update()
    )
    quiz = result.scalar_one_or_none()
    if quiz is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found")

    now = datetime.utcnow()
    if not quiz.start_time or now >= quiz.start_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Registration is only allowed for upcoming quizzes",
        )

    # Check if user is already registered
    existing = await db.execute(
        select(QuizRegistration).filter(
            QuizRegistration.quiz_id == quiz_id,
            QuizRegistration.user_id == current_user.id,
        )
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Already registered for this quiz")

    # Enforce seat limit
    if quiz.max_participants is not None:
        count_result = await db.execute(
            select(func.count(QuizRegistration.id)).filter(
                QuizRegistration.quiz_id == quiz_id,
                QuizRegistration.status == "REGISTERED",
            )
        )
        registered_count = count_result.scalar() or 0
        if registered_count >= quiz.max_participants:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Quiz is full. No seats available.",
            )

    registration = QuizRegistration(
        quiz_id=quiz_id,
        user_id=current_user.id,
        registered_at=now,
        status="REGISTERED",
    )
    db.add(registration)
    await db.commit()
    await db.refresh(registration)
    return registration


@router.get("/lobby/{quiz_id}")
async def get_lobby(
    quiz_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    result = await db.execute(select(Quiz).filter(Quiz.id == quiz_id))
    quiz = result.scalar_one_or_none()
    if quiz is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found")

    # Only REGISTERED participants can view the lobby
    reg_result = await db.execute(
        select(QuizRegistration).filter(
            QuizRegistration.quiz_id == quiz_id,
            QuizRegistration.user_id == current_user.id,
            QuizRegistration.status == "REGISTERED",
        )
    )
    if reg_result.scalar_one_or_none() is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only registered participants can view the lobby",
        )

    count_result = await db.execute(
        select(func.count(QuizRegistration.id)).filter(
            QuizRegistration.quiz_id == quiz_id,
            QuizRegistration.status == "REGISTERED",
        )
    )
    registered_count = count_result.scalar() or 0

    seats_available = (quiz.max_participants - registered_count) if quiz.max_participants is not None else None
    now = datetime.utcnow()

    return {
        "quiz_id": quiz.id,
        "title": quiz.title,
        "description": quiz.description,
        "start_time": quiz.start_time.isoformat() if quiz.start_time else None,
        "end_time": quiz.end_time.isoformat() if quiz.end_time else None,
        "max_participants": quiz.max_participants,
        "registered_count": registered_count,
        "seats_available": seats_available,
        "server_time": now.isoformat(),
        "is_registered": True,
    }


@router.post("/start/{quiz_id}", response_model=QuizSessionResponse, status_code=status.HTTP_201_CREATED)
async def start_quiz(
    quiz_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    result = await db.execute(select(Quiz).filter(Quiz.id == quiz_id, Quiz.active == True))
    quiz = result.scalar_one_or_none()
    if quiz is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found or not active")

    now = datetime.utcnow()

    # Scheduling checks
    if quiz.start_time and now < quiz.start_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Quiz has not started yet",
        )
    if quiz.end_time and now > quiz.end_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Quiz has already ended",
        )

    # Registration check: only when max_participants is set
    if quiz.max_participants is not None:
        reg_result = await db.execute(
            select(QuizRegistration).filter(
                QuizRegistration.quiz_id == quiz_id,
                QuizRegistration.user_id == current_user.id,
                QuizRegistration.status == "REGISTERED",
            )
        )
        if reg_result.scalar_one_or_none() is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not registered for this quiz",
            )

    # Prevent duplicate active sessions
    result = await db.execute(
        select(QuizSession).filter(
            QuizSession.user_id == current_user.id,
            QuizSession.quiz_id == quiz_id,
            QuizSession.completed == False,
        )
    )
    if result.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You already have an active session for this quiz",
        )

    # Get all questions for the quiz
    result = await db.execute(select(Question).filter(Question.quiz_id == quiz_id))
    all_questions = result.scalars().all()

    if len(all_questions) < 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Quiz must have at least 5 questions",
        )

    selected_questions = random.sample(all_questions, 5)
    total_selected = len(selected_questions)

    # Compute per-question deadline when quiz is scheduled
    time_per_question_seconds: Optional[float] = None
    if quiz.start_time and quiz.end_time:
        total_duration = (quiz.end_time - quiz.start_time).total_seconds()
        time_per_question_seconds = total_duration / total_selected

    # Determine how many questions have already expired (late join)
    expired_count = 0
    if time_per_question_seconds and quiz.start_time:
        elapsed = (now - quiz.start_time).total_seconds()
        expired_count = int(elapsed // time_per_question_seconds)
        # Always leave at least one question for the participant
        expired_count = min(expired_count, total_selected - 1)

    # Create quiz session
    session = QuizSession(
        quiz_id=quiz_id,
        user_id=current_user.id,
        completed=False,
    )
    db.add(session)
    await db.flush()

    # Create session questions with optional deadlines and auto-skip for expired ones
    for i, question in enumerate(selected_questions):
        sq_status = "NOT_ATTEMPTED" if i < expired_count else "pending"

        question_deadline = None
        if time_per_question_seconds and quiz.start_time:
            question_deadline = quiz.start_time + timedelta(seconds=(i + 1) * time_per_question_seconds)

        session_question = SessionQuestion(
            session_id=session.id,
            question_id=question.id,
            status=sq_status,
            question_deadline=question_deadline,
        )
        db.add(session_question)

    await db.commit()
    await db.refresh(session)
    return session


@router.get("/question/{session_id}", response_model=QuestionFetchResponse)
async def fetch_question(
    session_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    result = await db.execute(select(QuizSession).filter(QuizSession.id == session_id))
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    if session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    if session.completed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Quiz session is already completed")

    result = await db.execute(
        select(SessionQuestion).filter(SessionQuestion.session_id == session_id).order_by(SessionQuestion.id)
    )
    session_questions = result.scalars().all()

    # Auto-advance past any questions whose deadline has already passed
    changed = False
    now = datetime.utcnow()
    for sq in session_questions:
        if sq.status == "pending" and sq.question_deadline and now > sq.question_deadline:
            sq.status = "NOT_ATTEMPTED"
            sq.answered_at = now
            db.add(sq)
            changed = True

    if changed:
        await db.commit()
        # Re-fetch to get updated state
        result = await db.execute(
            select(SessionQuestion).filter(SessionQuestion.session_id == session_id).order_by(SessionQuestion.id)
        )
        session_questions = result.scalars().all()

    current_sq = None
    question_index = 0
    for idx, sq in enumerate(session_questions):
        if sq.status in ["pending", "answered_at"]:
            current_sq = sq
            question_index = idx
            break

    if current_sq is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No pending questions in this session")

    # Start per-question timer on first fetch
    if current_sq.shown_at is None:
        current_sq.shown_at = datetime.utcnow()
        db.add(current_sq)
        await db.commit()
        await db.refresh(current_sq)

    result = await db.execute(select(Question).filter(Question.id == current_sq.question_id))
    question = result.scalar_one_or_none()
    if question is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    # Use absolute deadline if set; otherwise fall back to 30-second window from shown_at
    if current_sq.question_deadline:
        time_remaining = get_remaining_time_from_deadline(current_sq.question_deadline)
    else:
        time_remaining = get_remaining_time(current_sq.shown_at)

    return QuestionFetchResponse(
        session_question_id=current_sq.id,
        question={
            "id": question.id,
            "text": question.text,
            "option_a": question.option_a,
            "option_b": question.option_b,
            "option_c": question.option_c,
            "option_d": question.option_d,
            "difficulty": question.difficulty,
        },
        time_remaining_seconds=time_remaining,
        question_number=question_index + 1,
    )


@router.post("/answer", response_model=AnswerResponse)
async def submit_answer(
    answer_in: AnswerSubmit,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    result = await db.execute(select(SessionQuestion).filter(SessionQuestion.id == answer_in.session_question_id))
    session_question = result.scalar_one_or_none()
    if session_question is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session question not found")

    result = await db.execute(select(QuizSession).filter(QuizSession.id == session_question.session_id))
    session = result.scalar_one_or_none()
    if session is None or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    if session.completed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Quiz session is already completed")

    result = await db.execute(select(Question).filter(Question.id == session_question.question_id))
    question = result.scalar_one_or_none()
    if question is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    now = datetime.utcnow()

    # Check timeout using absolute deadline if set, otherwise 30-second window
    timed_out = False
    if session_question.question_deadline:
        timed_out = is_deadline_passed(session_question.question_deadline)
    elif session_question.shown_at:
        timed_out = is_question_timeout(session_question.shown_at)

    if timed_out:
        session_question.status = "NOT_ATTEMPTED"
        session_question.answered_at = now
        db.add(session_question)
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question time limit exceeded. Marked as NOT_ATTEMPTED",
        )

    time_taken = get_time_taken(session_question.shown_at, now) if session_question.shown_at else 0
    is_correct = answer_in.selected_option.upper() == question.correct_option

    answer = Answer(
        session_id=session.id,
        question_id=question.id,
        selected_option=answer_in.selected_option.upper(),
        correct=is_correct,
        time_taken=time_taken,
        answered_at=now,
    )
    db.add(answer)

    session_question.status = "answered"
    session_question.answered_at = now
    db.add(session_question)

    await db.commit()
    await db.refresh(answer)
    return answer


@router.post("/auto-skip/{session_id}")
async def auto_skip_question(
    session_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    result = await db.execute(select(QuizSession).filter(QuizSession.id == session_id))
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    if session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    if session.completed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Quiz session is already completed")

    result = await db.execute(
        select(SessionQuestion).filter(SessionQuestion.session_id == session_id).order_by(SessionQuestion.id)
    )
    session_questions = result.scalars().all()

    current_question = None
    for sq in session_questions:
        if sq.status == "pending":
            current_question = sq
            break

    if current_question is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No pending questions")

    if current_question.shown_at is None and current_question.question_deadline is None:
        return {"message": "Question has not been shown yet", "time_remaining_seconds": 30, "skipped": False}

    # Determine if timed out using deadline or shown_at
    now = datetime.utcnow()
    timed_out = False
    remaining = 0

    if current_question.question_deadline:
        timed_out = is_deadline_passed(current_question.question_deadline)
        remaining = get_remaining_time_from_deadline(current_question.question_deadline)
    elif current_question.shown_at:
        timed_out = is_question_timeout(current_question.shown_at)
        remaining = get_remaining_time(current_question.shown_at)

    if timed_out:
        current_question.status = "NOT_ATTEMPTED"
        current_question.answered_at = now
        db.add(current_question)
        await db.commit()
        return {"message": "Question marked as NOT_ATTEMPTED and skipped", "skipped": True}

    return {"message": "Question still has time remaining", "time_remaining_seconds": remaining, "skipped": False}


@router.post("/complete/{session_id}")
async def complete_quiz(
    session_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    result = await db.execute(select(QuizSession).filter(QuizSession.id == session_id))
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    if session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    if session.completed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Quiz session already completed")

    result = await db.execute(
        select(SessionQuestion).filter(SessionQuestion.session_id == session_id).order_by(SessionQuestion.id)
    )
    session_questions = result.scalars().all()

    for sq in session_questions:
        if sq.status not in ["answered", "NOT_ATTEMPTED"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Not all questions have been answered or skipped",
            )

    result = await db.execute(select(Answer).filter(Answer.session_id == session_id))
    answers = result.scalars().all()

    total_questions = len(session_questions)
    correct_answers = sum(1 for answer in answers if answer.correct)
    wrong_answers = len(answers) - correct_answers
    not_attempted = total_questions - len(answers)

    score = float(correct_answers)
    percentage = (correct_answers / total_questions) * 100 if total_questions > 0 else 0

    quiz_result = Result(
        session_id=session_id,
        total_questions=total_questions,
        correct_answers=correct_answers,
        wrong_answers=wrong_answers,
        not_attempted=not_attempted,
        score=score,
        percentage=percentage,
        completed_at=datetime.utcnow(),
    )
    db.add(quiz_result)

    session.completed = True
    db.add(session)

    await db.commit()
    await db.refresh(quiz_result)
    return quiz_result


@router.get("/result/{session_id}")
async def get_result(
    session_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    result = await db.execute(select(QuizSession).filter(QuizSession.id == session_id))
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    if session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    if not session.completed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Quiz session is not completed yet")

    result = await db.execute(select(Result).filter(Result.session_id == session_id))
    quiz_result = result.scalar_one_or_none()
    if quiz_result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Result not found")

    return quiz_result
