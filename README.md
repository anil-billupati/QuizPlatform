# QuizPlatform

A full-featured Quiz Management and Scoring Platform built with FastAPI and PostgreSQL. Admins create and manage quizzes; participants take timed quizzes, get scored instantly, and compete on leaderboards.

---

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [How It Works](#how-it-works)
- [API Reference](#api-reference)
- [Running the Project](#running-the-project)
- [Environment Variables](#environment-variables)
- [Security](#security)

---

## Features

### User Management
- Registration and login with JWT-based authentication
- Two roles: **ADMIN** and **PARTICIPANT**
- Role-based access control on every protected endpoint

### Quiz Management (Admin)
- Create, update, and delete quizzes
- Activate or deactivate quizzes to control participant access
- Add questions individually or in bulk (multiple at once)
- Questions support four options (A/B/C/D), a correct answer, and a difficulty level (easy / medium / hard)

### Quiz Taking (Participant)
- Browse all active quizzes
- Start a session — 5 questions are randomly selected from the quiz pool
- Each question has a **30-second timer**; unanswered questions are auto-marked as NOT_ATTEMPTED
- Submit answers one at a time; instant correct/wrong feedback per answer

### Scoring & Results
- Score = 1 point per correct answer (out of 5)
- Result breakdown: correct, wrong, not attempted, percentage
- Full result stored per session and retrievable at any time

### Leaderboards
- Per-quiz leaderboard ranked by score (descending) then completion time (ascending)
- Anyone can view a quiz leaderboard without logging in

### Dashboards
- **Admin dashboard**: total users, quizzes, questions, active sessions, completed sessions
- **Participant dashboard**: attempt history, scores, rankings, average score, active session info

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.12 |
| Web Framework | FastAPI 0.100+ |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy 2.0 (async) |
| DB Driver | asyncpg |
| Auth | JWT via python-jose |
| Password Hashing | bcrypt via passlib |
| Data Validation | Pydantic v2 |
| Containerization | Docker & Docker Compose |
| ASGI Server | Uvicorn |

---

## Project Structure

```
QuizPlatform/
├── app/
│   ├── api/
│   │   └── v1/
│   │       └── endpoints/
│   │           ├── admin.py        # Admin quiz & question management
│   │           ├── auth.py         # Registration & login
│   │           ├── leaderboard.py  # Quiz leaderboards
│   │           ├── participant.py  # Participant dashboard
│   │           ├── quiz.py         # Quiz session flow
│   │           └── quizzes.py      # Public quiz listing
│   ├── core/
│   │   ├── config.py               # App settings from .env
│   │   ├── exceptions.py           # Global exception handlers
│   │   ├── logging_config.py       # Logging setup
│   │   ├── security.py             # JWT, password hashing, auth dependencies
│   │   └── timer.py                # Question timer logic
│   ├── db/
│   │   ├── base.py                 # SQLAlchemy Base
│   │   └── session.py              # Async engine & session factory
│   ├── models/                     # SQLAlchemy ORM models
│   ├── schemas/                    # Pydantic request/response schemas
│   └── main.py                     # FastAPI app, startup (creates tables)
├── docker-compose.yml
├── docker-compose.prod.yml
├── Dockerfile
├── requirements.txt
└── .env
```

---

## How It Works

### Typical Admin Flow
1. Register with role `ADMIN`, log in, get a JWT token
2. Create a quiz (`POST /api/admin/quizzes`)
3. Add questions in bulk (`POST /api/admin/questions/bulk`)
4. Activate the quiz (`PUT /api/admin/quizzes/{id}` with `"active": true`)

### Typical Participant Flow
1. Register with role `PARTICIPANT`, log in, get a JWT token
2. Browse active quizzes (`GET /api/quizzes/`)
3. Start a session (`POST /api/quiz/start/{quiz_id}`)
4. Fetch current question (`GET /api/quiz/question/{session_id}`)
5. Submit answer within 30 seconds (`POST /api/quiz/answer`)
6. Repeat steps 4–5 for all 5 questions
7. Complete the quiz (`POST /api/quiz/complete/{session_id}`)
8. View result (`GET /api/quiz/result/{session_id}`)

---

## API Reference

All endpoints are prefixed with `/api`. Protected endpoints require the header:
```
Authorization: Bearer <your_jwt_token>
```

### Authentication

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/api/auth/register` | None | Register a new user (role: ADMIN or PARTICIPANT) |
| POST | `/api/auth/login` | None | Login and receive a JWT access token |

**Register request body:**
```json
{
  "email": "user@example.com",
  "password": "yourpassword",
  "role": "PARTICIPANT"
}
```

**Login response:**
```json
{
  "access_token": "eyJ...",
  "token_type": "bearer"
}
```

---

### Public Quizzes

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/quizzes/` | None | List all active quizzes |
| GET | `/api/quizzes/{quiz_id}` | None | Get details of an active quiz |

---

### Admin — Quiz Management

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/admin/status` | Admin | Verify admin token and return user info |
| POST | `/api/admin/quizzes` | Admin | Create a new quiz |
| GET | `/api/admin/quizzes` | Admin | List all quizzes (active and inactive) |
| PUT | `/api/admin/quizzes/{quiz_id}` | Admin | Update quiz title, description, or active status |
| DELETE | `/api/admin/quizzes/{quiz_id}` | Admin | Delete a quiz and all its questions |
| GET | `/api/admin/dashboard` | Admin | Platform metrics (users, quizzes, sessions) |

**Create quiz request body:**
```json
{
  "title": "Python Basics",
  "description": "Test your Python knowledge",
  "active": false
}
```

---

### Admin — Question Management

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/api/admin/questions` | Admin | Add a single question to a quiz |
| POST | `/api/admin/questions/bulk` | Admin | Add multiple questions to a quiz at once |
| GET | `/api/admin/questions/{question_id}` | Admin | Get question details by ID |
| PUT | `/api/admin/questions/{question_id}` | Admin | Update a question |
| DELETE | `/api/admin/questions/{question_id}` | Admin | Delete a question |

**Bulk create questions request body:**
```json
{
  "quiz_id": 1,
  "questions": [
    {
      "text": "What is a Python list?",
      "option_a": "An ordered mutable sequence",
      "option_b": "An unordered set",
      "option_c": "A key-value store",
      "option_d": "An immutable tuple",
      "correct_option": "A",
      "difficulty": "easy"
    },
    {
      "text": "Which keyword defines a function in Python?",
      "option_a": "func",
      "option_b": "define",
      "option_c": "def",
      "option_d": "fun",
      "correct_option": "C",
      "difficulty": "easy"
    }
  ]
}
```

**Bulk create response:**
```json
{
  "created": 2,
  "questions": [...]
}
```

> `correct_option` must be one of: `A`, `B`, `C`, `D`
> `difficulty` must be one of: `easy`, `medium`, `hard`

---

### Quiz Taking

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/api/quiz/start/{quiz_id}` | Any user | Start a quiz session (selects 5 random questions) |
| GET | `/api/quiz/question/{session_id}` | Any user | Fetch the current unanswered question |
| POST | `/api/quiz/answer` | Any user | Submit an answer to the current question |
| POST | `/api/quiz/auto-skip/{session_id}` | Any user | Skip a question that has timed out |
| POST | `/api/quiz/complete/{session_id}` | Any user | Finish the session and calculate score |
| GET | `/api/quiz/result/{session_id}` | Any user | Retrieve the result of a completed session |

**Submit answer request body:**
```json
{
  "session_question_id": 12,
  "selected_option": "B"
}
```

**Result response example:**
```json
{
  "total_questions": 5,
  "correct_answers": 3,
  "wrong_answers": 1,
  "not_attempted": 1,
  "score": 3.0,
  "percentage": 60.0,
  "completed_at": "2026-06-15T12:00:00"
}
```

---

### Leaderboard

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/leaderboard/{quiz_id}` | None | Get ranked leaderboard for a quiz |

**Leaderboard response example:**
```json
{
  "quiz_id": 1,
  "quiz_title": "Python Basics",
  "entries": [
    {
      "rank": 1,
      "user_email": "alice@example.com",
      "score": 5.0,
      "percentage": 100.0,
      "time_taken": 87,
      "completed_at": "2026-06-15T11:45:00"
    }
  ]
}
```

---

### Participant

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/participant/status` | Participant | Verify participant token and return user info |
| GET | `/api/participant/dashboard` | Any user | View attempt history, scores, and rankings |

---

## Running the Project

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and [Docker Compose](https://docs.docker.com/compose/) — recommended
- Or: Python 3.12+, PostgreSQL 16, pip

---

### Option 1: Docker (Recommended)

**1. Clone the repository:**
```bash
git clone <repo-url>
cd QuizPlatform
```

**2. Create your environment file:**
```bash
cp .env.example .env
```
Edit `.env` if you want to change the defaults (the defaults work out of the box with Docker).

**3. Start everything:**
```bash
docker-compose up -d
```

Docker will:
- Start a PostgreSQL 16 container
- Build and start the FastAPI app
- Wait for the database to be healthy before starting the web service
- Create all database tables automatically on startup

**4. Access the API:**

| URL | Description |
|---|---|
| http://localhost:8000 | Health check |
| http://localhost:8000/api | API root |
| http://localhost:8000/docs | Swagger UI (interactive) |
| http://localhost:8000/redoc | ReDoc documentation |

**5. Stop the services:**
```bash
docker-compose down
```

To also remove the database volume (wipes all data):
```bash
docker-compose down -v
```

---

### Option 2: Local Setup

**1. Create and activate a virtual environment:**
```bash
python -m venv venv

# macOS/Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

**2. Install dependencies:**
```bash
pip install -r requirements.txt
```

**3. Create a PostgreSQL database:**
```bash
createdb quizplatform
```

**4. Configure environment variables:**
```bash
cp .env.example .env
# Edit .env with your local PostgreSQL credentials
```

**5. Start the server:**
```bash
uvicorn app.main:app --reload
```

The app creates all tables automatically on startup. No migration command needed.

---

### Production Deployment

```bash
docker-compose -f docker-compose.prod.yml up -d
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `postgresql+asyncpg://user:password@db:5432/quizplatform` | Full async database URL |
| `POSTGRES_USER` | `user` | PostgreSQL username |
| `POSTGRES_PASSWORD` | `password` | PostgreSQL password |
| `POSTGRES_DB` | `quizplatform` | PostgreSQL database name |
| `JWT_SECRET_KEY` | `your-secret-key-change-in-production` | Secret used to sign JWT tokens — **change this in production** |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `120` | JWT token lifetime in minutes |

---

## Security

- Passwords are hashed with **bcrypt** before storage — plain-text passwords are never saved
- All protected routes verify the JWT token on every request
- Admin routes additionally verify the user's role is `ADMIN`
- SQL injection is prevented by SQLAlchemy's parameterized queries
- Input validation is enforced by Pydantic on all request bodies

---

**Built with FastAPI**
