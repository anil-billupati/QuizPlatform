from fastapi import FastAPI
import logging

from app.api.v1 import api_router
from app.core.exceptions import add_exception_handlers
from app.core import logging_config
from app.db.base import Base
from app.db.session import engine
import app.models  # noqa: F401 — registers all models with Base.metadata

# Initialize logging
logger = logging.getLogger("app")

# OpenAPI metadata
description = """
QuizPlatform API - A comprehensive quiz management and scoring system

## Features

### Authentication
- User registration and login
- JWT token-based authentication
- Role-based access control (ADMIN, PARTICIPANT)

### Quiz Management
- Admins can create and manage quizzes
- Add multiple-choice questions with difficulty levels
- Activate/deactivate quizzes

### Quiz Taking
- Participants can browse and start active quizzes
- 30-second timer per question
- Automatic answer validation and scoring
- Real-time leaderboards

### Analytics
- Admin dashboard with platform metrics
- Participant dashboard with attempt history and rankings
- Detailed quiz results and performance tracking
"""

app = FastAPI(
    title="QuizPlatform",
    description=description,
    version="1.0.0",
    terms_of_service="https://example.com/terms",
    contact={
        "name": "QuizPlatform Support",
        "url": "https://example.com/contact",
        "email": "support@example.com",
    },
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT",
    },
)

add_exception_handlers(app)
app.include_router(api_router, prefix="/api")

@app.get("/", tags=["Health"])
async def root():
    """Health check endpoint."""
    logger.info("Root endpoint accessed")
    return {"message": "QuizPlatform is running", "version": "1.0.0"}

@app.on_event("startup")
async def startup_event():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Application starting up")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Application shutting down")
