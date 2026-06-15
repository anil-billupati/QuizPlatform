from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from datetime import datetime
import random

from app.core.security import get_current_user, get_optional_user
from app.core.timer import is_question_timeout, get_time_taken
from app.db.session import get_db
from app.models.answer import Answer
from app.models.question import Question
from app.models.quiz import Quiz
from app.models.quiz_session import QuizSession
from app.models.result import Result
from app.models.session_question import SessionQuestion
from app.schemas.answer import AnswerSubmit, AnswerResponse
from app.schemas.question_fetch import QuestionFetchResponse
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


@router.post("/start/{quiz_id}", response_model=QuizSessionResponse, status_code=status.HTTP_201_CREATED, summary="Start Quiz Session", tags=["Quiz Taking"])
async def start_quiz(
    quiz_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Initialize a new quiz session with 5 randomly selected questions.
    
    - **quiz_id**: The ID of the quiz to start
    - Returns a session object with session ID and initial state
    
    **Validation:**
    - Quiz must exist and be active
    - User cannot have multiple active sessions for the same quiz
    - Quiz must have at least 5 questions
    
    **Returns:** QuizSessionResponse with session details
    """
    result = await db.execute(select(Quiz).filter(Quiz.id == quiz_id, Quiz.active == True))
    quiz = result.scalar_one_or_none()
    if quiz is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found or not active")

    # Check if user already has an active session for this quiz
    result = await db.execute(
        select(QuizSession).filter(
            QuizSession.user_id == current_user.id,
            QuizSession.quiz_id == quiz_id,
            QuizSession.completed == False,
        )
    )
    active_session = result.scalar_one_or_none()
    if active_session is not None:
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

    # Randomly select 5 questions
    selected_questions = random.sample(all_questions, 5)

    # Create quiz session
    session = QuizSession(
        quiz_id=quiz_id,
        user_id=current_user.id,
        completed=False,
    )
    db.add(session)
    await db.flush()

    # Create session questions
    for question in selected_questions:
        session_question = SessionQuestion(
            session_id=session.id,
            question_id=question.id,
            status="pending",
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
    # Get the session
    result = await db.execute(select(QuizSession).filter(QuizSession.id == session_id))
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    # Verify the session belongs to the current user
    if session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    # Check if session is completed
    if session.completed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Quiz session is already completed")

    # Get all session questions ordered by ID to maintain sequence
    result = await db.execute(
        select(SessionQuestion).filter(SessionQuestion.session_id == session_id).order_by(SessionQuestion.id)
    )
    session_questions = result.scalars().all()

    # Find the first unanswered question
    current_question = None
    question_index = 0
    for idx, sq in enumerate(session_questions):
        if sq.status in ["pending", "answered_at"]:
            current_question = sq
            question_index = idx
            break

    if current_question is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No pending questions in this session")

    # Start the 30-second timer the first time this question is fetched
    if current_question.shown_at is None:
        current_question.shown_at = datetime.utcnow()
        db.add(current_question)
        await db.commit()
        await db.refresh(current_question)

    # Get the question details
    result = await db.execute(select(Question).filter(Question.id == current_question.question_id))
    question = result.scalar_one_or_none()

    if question is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    # Calculate remaining time (30 seconds per question)
    elapsed_time = (datetime.utcnow() - current_question.shown_at).total_seconds()
    remaining_time = max(0, 30 - int(elapsed_time))

    # Build response without correct answer
    return QuestionFetchResponse(
        session_question_id=current_question.id,
        question={
            "id": question.id,
            "text": question.text,
            "option_a": question.option_a,
            "option_b": question.option_b,
            "option_c": question.option_c,
            "option_d": question.option_d,
            "difficulty": question.difficulty,
        },
        remaining_time=remaining_time,
        question_number=question_index + 1,
    )


@router.post("/answer", response_model=AnswerResponse)
async def submit_answer(
    answer_in: AnswerSubmit,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    # Get the session question
    result = await db.execute(select(SessionQuestion).filter(SessionQuestion.id == answer_in.session_question_id))
    session_question = result.scalar_one_or_none()
    if session_question is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session question not found")

    # Get the session to verify ownership
    result = await db.execute(select(QuizSession).filter(QuizSession.id == session_question.session_id))
    session = result.scalar_one_or_none()
    if session is None or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    # Check if session is completed
    if session.completed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Quiz session is already completed")

    # Get the question
    result = await db.execute(select(Question).filter(Question.id == session_question.question_id))
    question = result.scalar_one_or_none()
    if question is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    now = datetime.utcnow()

    # Check if question has timed out (> 30 seconds)
    if is_question_timeout(session_question.shown_at):
        # Mark as NOT_ATTEMPTED
        session_question.status = "NOT_ATTEMPTED"
        session_question.answered_at = now
        db.add(session_question)
        await db.commit()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question time limit exceeded. Marked as NOT_ATTEMPTED",
        )

    # Calculate time taken
    time_taken = get_time_taken(session_question.shown_at, now)

    # Check if answer is correct
    is_correct = answer_in.selected_option.upper() == question.correct_option

    # Create answer record
    answer = Answer(
        session_id=session.id,
        question_id=question.id,
        selected_option=answer_in.selected_option.upper(),
        correct=is_correct,
        time_taken=time_taken,
        answered_at=now,
    )
    db.add(answer)

    # Update session question status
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
    # Get the session
    result = await db.execute(select(QuizSession).filter(QuizSession.id == session_id))
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    # Verify ownership
    if session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    # Check if session is completed
    if session.completed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Quiz session is already completed")

    # Get all session questions
    result = await db.execute(
        select(SessionQuestion).filter(SessionQuestion.session_id == session_id).order_by(SessionQuestion.id)
    )
    session_questions = result.scalars().all()

    # Find the first unanswered question
    current_question = None
    for sq in session_questions:
        if sq.status in ["pending"]:
            current_question = sq
            break

    if current_question is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No pending questions")

    # A question that was never fetched cannot have timed out
    if current_question.shown_at is None:
        return {"message": "Question has not been shown yet", "remaining_time": 30, "skipped": False}

    # Check if question has timed out
    if is_question_timeout(current_question.shown_at):
        # Mark as NOT_ATTEMPTED
        current_question.status = "NOT_ATTEMPTED"
        current_question.answered_at = datetime.utcnow()
        db.add(current_question)
        await db.commit()

        return {"message": "Question marked as NOT_ATTEMPTED and skipped", "skipped": True}
    else:
        remaining_time = max(0, 30 - int((datetime.utcnow() - current_question.shown_at).total_seconds()))
        return {"message": "Question still has time remaining", "remaining_time": remaining_time, "skipped": False}


@router.post("/complete/{session_id}")
async def complete_quiz(
    session_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    # Get the session
    result = await db.execute(select(QuizSession).filter(QuizSession.id == session_id))
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    # Verify ownership
    if session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    # Check if already completed
    if session.completed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Quiz session already completed")

    # Get all session questions
    result = await db.execute(
        select(SessionQuestion).filter(SessionQuestion.session_id == session_id).order_by(SessionQuestion.id)
    )
    session_questions = result.scalars().all()

    # Check if all questions are answered or NOT_ATTEMPTED
    for sq in session_questions:
        if sq.status not in ["answered", "NOT_ATTEMPTED"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Not all questions have been answered or skipped",
            )

    # Get all answers for this session
    result = await db.execute(select(Answer).filter(Answer.session_id == session_id))
    answers = result.scalars().all()

    # Calculate statistics
    total_questions = len(session_questions)
    correct_answers = sum(1 for answer in answers if answer.correct)
    wrong_answers = len(answers) - correct_answers
    not_attempted = total_questions - len(answers)

    # Calculate score (1 point per correct answer)
    score = float(correct_answers)
    percentage = (correct_answers / total_questions) * 100 if total_questions > 0 else 0

    # Create result record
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

    # Mark session as completed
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
    # Get the session
    result = await db.execute(select(QuizSession).filter(QuizSession.id == session_id))
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    # Verify ownership
    if session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    # Check if session is completed
    if not session.completed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Quiz session is not completed yet")

    # Get the result
    result = await db.execute(select(Result).filter(Result.session_id == session_id))
    quiz_result = result.scalar_one_or_none()
    if quiz_result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Result not found")

    return quiz_result
