from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.security import get_current_admin_user
from app.db.session import get_db
from app.models.question import Question
from app.models.quiz import Quiz
from app.models.quiz_registration import QuizRegistration
from app.models.quiz_session import QuizSession
from app.models.user import User
from app.schemas.auth import UserResponse
from app.schemas.dashboard import AdminDashboardMetrics
from app.schemas.question import BulkQuestionCreate, BulkQuestionResponse, QuestionCreate, QuestionResponse, QuestionUpdate
from app.schemas.quiz import QuizCreate, QuizListResponse, QuizResponse, QuizUpdate

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/status", response_model=UserResponse)
async def admin_status(current_user=Depends(get_current_admin_user)):
    return current_user


@router.post("/quizzes", response_model=QuizResponse, status_code=status.HTTP_201_CREATED)
async def create_quiz(
    quiz_in: QuizCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    quiz = Quiz(
        title=quiz_in.title,
        description=quiz_in.description,
        active=quiz_in.active,
        created_by_id=current_user.id,
        start_time=quiz_in.start_time,
        end_time=quiz_in.end_time,
        max_participants=quiz_in.max_participants,
    )
    db.add(quiz)
    await db.commit()
    await db.refresh(quiz)
    return quiz


@router.get("/quizzes", response_model=QuizListResponse)
async def list_quizzes(db: AsyncSession = Depends(get_db), current_user=Depends(get_current_admin_user)):
    result = await db.execute(select(Quiz))
    quizzes = result.scalars().all()
    if not quizzes:
        return QuizListResponse(quizzes=[], message="No quizzes created till now")
    return QuizListResponse(quizzes=list(quizzes))


@router.put("/quizzes/{quiz_id}", response_model=QuizResponse)
async def update_quiz(
    quiz_id: int,
    quiz_in: QuizUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    result = await db.execute(select(Quiz).filter(Quiz.id == quiz_id))
    quiz = result.scalar_one_or_none()
    if quiz is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found")

    if quiz_in.title is not None:
        quiz.title = quiz_in.title
    if quiz_in.description is not None:
        quiz.description = quiz_in.description
    if quiz_in.active is not None:
        quiz.active = quiz_in.active
    if quiz_in.start_time is not None:
        quiz.start_time = quiz_in.start_time
    if quiz_in.end_time is not None:
        quiz.end_time = quiz_in.end_time
    if quiz_in.max_participants is not None:
        quiz.max_participants = quiz_in.max_participants

    # Cross-validate with merged values (handles partial updates)
    final_start = quiz.start_time
    final_end = quiz.end_time
    if final_start and final_end and final_end <= final_start:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="end_time must be after start_time",
        )

    db.add(quiz)
    await db.commit()
    await db.refresh(quiz)
    return quiz


@router.delete("/quizzes/{quiz_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_quiz(
    quiz_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    result = await db.execute(select(Quiz).filter(Quiz.id == quiz_id))
    quiz = result.scalar_one_or_none()
    if quiz is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found")

    await db.delete(quiz)
    await db.commit()
    return None


@router.post("/questions", response_model=QuestionResponse, status_code=status.HTTP_201_CREATED)
async def create_question(
    question_in: QuestionCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    result = await db.execute(select(Quiz).filter(Quiz.id == question_in.quiz_id))
    quiz = result.scalar_one_or_none()
    if quiz is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found")

    question = Question(
        quiz_id=question_in.quiz_id,
        text=question_in.text,
        option_a=question_in.option_a,
        option_b=question_in.option_b,
        option_c=question_in.option_c,
        option_d=question_in.option_d,
        correct_option=question_in.correct_option.value,
        difficulty=question_in.difficulty,
    )
    db.add(question)
    await db.commit()
    await db.refresh(question)
    return question


@router.post("/questions/bulk", response_model=BulkQuestionResponse, status_code=status.HTTP_201_CREATED)
async def bulk_create_questions(
    payload: BulkQuestionCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    result = await db.execute(select(Quiz).filter(Quiz.id == payload.quiz_id))
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found")

    questions = [
        Question(
            quiz_id=payload.quiz_id,
            text=item.text,
            option_a=item.option_a,
            option_b=item.option_b,
            option_c=item.option_c,
            option_d=item.option_d,
            correct_option=item.correct_option.value,
            difficulty=item.difficulty,
        )
        for item in payload.questions
    ]
    db.add_all(questions)
    await db.commit()
    for q in questions:
        await db.refresh(q)

    return BulkQuestionResponse(created=len(questions), questions=questions)


@router.get("/questions/{question_id}", response_model=QuestionResponse)
async def get_question(
    question_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    result = await db.execute(select(Question).filter(Question.id == question_id))
    question = result.scalar_one_or_none()
    if question is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    return question


@router.put("/questions/{question_id}", response_model=QuestionResponse)
async def update_question(
    question_id: int,
    question_in: QuestionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    result = await db.execute(select(Question).filter(Question.id == question_id))
    question = result.scalar_one_or_none()
    if question is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    if question_in.text is not None:
        question.text = question_in.text
    if question_in.option_a is not None:
        question.option_a = question_in.option_a
    if question_in.option_b is not None:
        question.option_b = question_in.option_b
    if question_in.option_c is not None:
        question.option_c = question_in.option_c
    if question_in.option_d is not None:
        question.option_d = question_in.option_d
    if question_in.correct_option is not None:
        question.correct_option = question_in.correct_option.value
    if question_in.difficulty is not None:
        question.difficulty = question_in.difficulty

    db.add(question)
    await db.commit()
    await db.refresh(question)
    return question


@router.delete("/questions/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_question(
    question_id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    result = await db.execute(select(Question).filter(Question.id == question_id))
    question = result.scalar_one_or_none()
    if question is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    await db.delete(question)
    await db.commit()
    return None


@router.get("/dashboard", response_model=AdminDashboardMetrics, summary="Get Admin Dashboard Metrics", tags=["Admin Dashboard"])
async def get_admin_dashboard(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_admin_user),
):
    now = datetime.utcnow()

    result = await db.execute(select(func.count(User.id)))
    total_users = result.scalar() or 0

    result = await db.execute(select(func.count(Quiz.id)))
    total_quizzes = result.scalar() or 0

    result = await db.execute(select(func.count(Question.id)))
    total_questions = result.scalar() or 0

    result = await db.execute(select(func.count(QuizSession.id)).filter(QuizSession.completed == False))
    active_sessions = result.scalar() or 0

    result = await db.execute(select(func.count(QuizSession.id)).filter(QuizSession.completed == True))
    completed_sessions = result.scalar() or 0

    result = await db.execute(select(func.count(QuizRegistration.id)))
    total_registrations = result.scalar() or 0

    result = await db.execute(
        select(func.count(Quiz.id)).filter(
            Quiz.active == True,
            Quiz.start_time != None,
            Quiz.start_time > now,
        )
    )
    upcoming_quiz_count = result.scalar() or 0

    result = await db.execute(
        select(func.count(Quiz.id)).filter(
            Quiz.active == True,
            Quiz.end_time != None,
            Quiz.end_time < now,
        )
    )
    ended_quiz_count = result.scalar() or 0

    return AdminDashboardMetrics(
        total_users=total_users,
        total_quizzes=total_quizzes,
        total_questions=total_questions,
        active_sessions=active_sessions,
        completed_sessions=completed_sessions,
        total_registrations=total_registrations,
        upcoming_quiz_count=upcoming_quiz_count,
        ended_quiz_count=ended_quiz_count,
    )
