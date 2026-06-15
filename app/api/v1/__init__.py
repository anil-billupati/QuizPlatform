from fastapi import APIRouter

from app.api.v1.endpoints import admin, auth, leaderboard, participant, quiz, quizzes

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(admin.router)
api_router.include_router(participant.router)
api_router.include_router(quizzes.router)
api_router.include_router(quiz.router)
api_router.include_router(leaderboard.router)
