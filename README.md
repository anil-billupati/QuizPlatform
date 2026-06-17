# QuizPlatform

A full-featured Quiz Management and Scoring Platform built with FastAPI and PostgreSQL. Admins create and manage scheduled quizzes; participants register, wait in a lobby, take timed quizzes, get scored instantly, and compete on leaderboards.

---

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [How It Works](#how-it-works)
- [API Reference](#api-reference)
- [Running the Project](#running-the-project)
- [Environment Variables](#environment-variables)
- [Database Migration Notes](#database-migration-notes)
- [Security](#security)

---

## Features

### User Management
- Registration and login with JWT-based authentication
- Two roles: **ADMIN** and **PARTICIPANT**
- Role-based access control on every protected endpoint

### Quiz Scheduling
- Admins set a `start_time`, `end_time`, and optional `max_participants` on every quiz
- Quiz **status** is derived automatically based on current server time:
  - `UPCOMING` — quiz has not started yet
  - `ACTIVE` — quiz is currently running
  - `ENDED` — quiz window has closed
  - `UNSCHEDULED` — no start/end time set
- Filter public quiz listing by status (`?status=upcoming|active|ended|unscheduled`)
- Dedicated `GET /api/quizzes/upcoming` endpoint

### Seat-Limited Registration with Lobby
- Participants register for a quiz **before** it starts (`POST /api/quiz/register/{quiz_id}`)
- Registration uses `SELECT FOR UPDATE` row locking to safely handle concurrent seat requests
- If seats are full, returns `409 Conflict` — no waitlist, first-come first-served
- Lobby endpoint (`GET /api/quiz/lobby/{quiz_id}`) shows seat count, countdown timer via `server_time`, and registration status

### Quiz Taking (Participant)
- Only **REGISTERED** participants can start a session (when `max_participants` is set)
- Sessions blocked if quiz is `UPCOMING` or `ENDED`
- 5 questions randomly selected from the quiz question pool
- Per-question **absolute deadline** calculated from `quiz.start_time` and total duration
- **Late join support**: questions whose time window has already expired are auto-marked `NOT_ATTEMPTED`; participant receives only the remaining questions

### Per-Question Timer
- Each `SessionQuestion` stores a `question_deadline` (absolute UTC timestamp)
- `GET /api/quiz/question/{session_id}` returns `time_remaining_seconds` = deadline − now
- If `time_remaining_seconds` reaches 0 when fetched, question is auto-skipped
- Falls back to a rolling 30-second timer for unscheduled quizzes

### Scoring & Results
- Score = 1 point per correct answer (out of 5)
- Result breakdown: correct, wrong, not attempted, percentage
- Full result stored per session and retrievable at any time

### Leaderboards
- Per-quiz leaderboard ranked by score (descending) then completion time (ascending)
- Anyone can view a quiz leaderboard without logging in

### Dashboards
- **Admin dashboard**: total users, quizzes, questions, active sessions, completed sessions, total registrations, upcoming quiz count, ended quiz count
- **Participant dashboard**: attempt history, scores, rankings, average score, active session info, **registered upcoming quizzes**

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
│   │           ├── quiz.py         # Quiz session flow, registration, lobby
│   │           └── quizzes.py      # Public quiz listing with status filter
│   ├── core/
│   │   ├── config.py               # App settings from .env
│   │   ├── exceptions.py           # Global exception handlers
│   │   ├── logging_config.py       # Logging setup
│   │   ├── security.py             # JWT, password hashing, auth dependencies
│   │   └── timer.py                # Question timer logic (rolling + deadline-based)
│   ├── db/
│   │   ├── base.py                 # SQLAlchemy Base
│   │   └── session.py              # Async engine & session factory
│   ├── models/
│   │   ├── answer.py
│   │   ├── question.py
│   │   ├── quiz.py                 # Includes start_time, end_time, max_participants
│   │   ├── quiz_registration.py    # QuizRegistration model (NEW)
│   │   ├── quiz_session.py
│   │   ├── result.py
│   │   ├── session_question.py     # Includes question_deadline
│   │   └── user.py
│   ├── schemas/
│   │   ├── quiz.py                 # QuizCreate/Update/Response with scheduling fields
│   │   ├── registration.py         # QuizRegistrationResponse (NEW)
│   │   ├── dashboard.py            # AdminDashboardMetrics with registration counts
│   │   ├── participant_dashboard.py # Includes registered_upcoming_quizzes
│   │   └── question_fetch.py       # Returns time_remaining_seconds
│   └── main.py                     # FastAPI app, startup (creates all tables)
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── .env
```

---

## How It Works

### Typical Admin Flow
1. Register with role `ADMIN`, log in, get a JWT token
2. Create a scheduled quiz with `start_time`, `end_time`, and `max_participants`
3. Add questions in bulk (`POST /api/admin/questions/bulk`) — minimum 5 required
4. Activate the quiz (`PUT /api/admin/quizzes/{id}` with `"active": true`)
5. Monitor the admin dashboard for registrations and session stats

### Typical Participant Flow
1. Register with role `PARTICIPANT`, log in, get a JWT token
2. Browse upcoming quizzes (`GET /api/quizzes/upcoming` or `GET /api/quizzes/?status=upcoming`)
3. Register for a quiz (`POST /api/quiz/register/{quiz_id}`) — only while status is `UPCOMING`
4. Wait in the lobby (`GET /api/quiz/lobby/{quiz_id}`) — check `server_time` for countdown
5. When the quiz goes `ACTIVE`, start a session (`POST /api/quiz/start/{quiz_id}`)
6. Fetch current question (`GET /api/quiz/question/{session_id}`) — check `time_remaining_seconds`
7. Submit answer before the deadline (`POST /api/quiz/answer`)
8. Repeat steps 6–7 for all questions (expired ones are auto-skipped)
9. Complete the quiz (`POST /api/quiz/complete/{session_id}`)
10. View result (`GET /api/quiz/result/{session_id}`) and leaderboard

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
  "password": "StrongP@ss1",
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

> Password must be at least 8 characters and contain uppercase, lowercase, digit, and special character.

---

### Public Quizzes

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/quizzes/` | None | List all active quizzes (optional `?status=` filter) |
| GET | `/api/quizzes/upcoming` | None | List only UPCOMING active quizzes |
| GET | `/api/quizzes/{quiz_id}` | None | Get details of a specific active quiz |

**Status filter values:** `UPCOMING`, `ACTIVE`, `ENDED`, `UNSCHEDULED`

```
GET /api/quizzes/?status=upcoming
```

**Quiz response includes computed `status` field:**
```json
{
  "id": 1,
  "title": "Python Basics",
  "description": "Test your Python knowledge",
  "active": true,
  "start_time": "2026-06-17T13:20:00",
  "end_time": "2026-06-17T13:30:00",
  "max_participants": 5,
  "status": "UPCOMING"
}
```

---

### Admin — Quiz Management

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/admin/status` | Admin | Verify admin token and return user info |
| POST | `/api/admin/quizzes` | Admin | Create a new quiz |
| GET | `/api/admin/quizzes` | Admin | List all quizzes (active and inactive) |
| PUT | `/api/admin/quizzes/{quiz_id}` | Admin | Update quiz fields |
| DELETE | `/api/admin/quizzes/{quiz_id}` | Admin | Delete a quiz and all its questions |
| GET | `/api/admin/dashboard` | Admin | Platform metrics |

**Create quiz request body:**
```json
{
  "title": "Quiz1",
  "description": "A timed quiz with seat limit",
  "active": true,
  "start_time": "2026-06-17T13:20:00.000Z",
  "end_time": "2026-06-17T13:30:00.000Z",
  "max_participants": 5
}
```

> `start_time` and `end_time` accept ISO 8601 strings (with or without timezone). Times are stored as naive UTC internally.  
> `end_time` must be after `start_time` — returns `400` otherwise.  
> `max_participants` is optional. If omitted, unlimited participants can register and play.

**Admin dashboard response:**
```json
{
  "total_users": 12,
  "total_quizzes": 3,
  "total_questions": 90,
  "active_sessions": 2,
  "completed_sessions": 15,
  "total_registrations": 8,
  "upcoming_quiz_count": 1,
  "ended_quiz_count": 1
}
```

---

### Admin — Question Management

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/api/admin/questions` | Admin | Add a single question to a quiz |
| POST | `/api/admin/questions/bulk` | Admin | Add multiple questions at once |
| GET | `/api/admin/questions/{question_id}` | Admin | Get question details |
| PUT | `/api/admin/questions/{question_id}` | Admin | Update a question |
| DELETE | `/api/admin/questions/{question_id}` | Admin | Delete a question |

**Single question request body (`POST /api/admin/questions`):**
```json
{
  "quiz_id": 1,
  "text": "What is the default port for PostgreSQL?",
  "option_a": "3306",
  "option_b": "5432",
  "option_c": "27017",
  "option_d": "6379",
  "correct_option": "B",
  "difficulty": "easy"
}
```

**Bulk create request body (`POST /api/admin/questions/bulk`):**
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

> `correct_option` must be one of: `A`, `B`, `C`, `D` (uppercase)  
> `difficulty` must be one of: `easy`, `medium`, `hard` (lowercase)  
> A quiz must have **at least 5 questions** before participants can start a session.

---

### Registration & Lobby

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/api/quiz/register/{quiz_id}` | Participant | Register for an upcoming quiz |
| GET | `/api/quiz/lobby/{quiz_id}` | Any logged-in user | View lobby details (seat count, countdown) |

**Register response:**
```json
{
  "id": 3,
  "quiz_id": 1,
  "user_id": 5,
  "registered_at": "2026-06-17T12:00:00",
  "status": "REGISTERED"
}
```

> Registration returns `400` if the quiz has already started or ended.  
> Returns `400` if you're already registered.  
> Returns `409` if the quiz is full (`max_participants` reached).  
> Uses `SELECT FOR UPDATE` to prevent race conditions under concurrent registrations.

**Lobby response:**
```json
{
  "quiz_id": 1,
  "title": "Quiz1",
  "description": "Quiz1",
  "start_time": "2026-06-17T13:20:00",
  "end_time": "2026-06-17T13:30:00",
  "max_participants": 5,
  "registered_count": 3,
  "seats_available": 2,
  "server_time": "2026-06-17T13:10:00",
  "is_registered": true
}
```

> Use `server_time` to calculate the countdown to `start_time` on the frontend.  
> Only `REGISTERED` participants can access the lobby.

---

### Quiz Taking

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/api/quiz/start/{quiz_id}` | Any logged-in user | Start a session (blocked if UPCOMING or ENDED) |
| GET | `/api/quiz/question/{session_id}` | Any logged-in user | Fetch the current question with time remaining |
| POST | `/api/quiz/answer` | Any logged-in user | Submit an answer before the deadline |
| POST | `/api/quiz/auto-skip/{session_id}` | Any logged-in user | Skip a question whose time has expired |
| POST | `/api/quiz/complete/{session_id}` | Any logged-in user | Finish the session and calculate score |
| GET | `/api/quiz/result/{session_id}` | Any logged-in user | Retrieve the result of a completed session |
| GET | `/api/quiz/sessions/{quiz_id}` | Optional | List sessions for a quiz |

**Start session — possible errors:**

| HTTP | Condition |
|---|---|
| 400 | Quiz has not started yet (status UPCOMING) |
| 400 | Quiz has already ended (status ENDED) |
| 403 | Not registered (when max_participants is set) |
| 400 | Already have an active session for this quiz |

**Late join behaviour:** If you start a session after the quiz has already begun, questions whose time window has already passed are automatically marked `NOT_ATTEMPTED`. You receive only the remaining questions.

**Fetch question response:**
```json
{
  "session_question_id": 7,
  "question": {
    "id": 12,
    "text": "What does SQL stand for?",
    "option_a": "Structured Query Language",
    "option_b": "Simple Query Language",
    "option_c": "Sequential Query Logic",
    "option_d": "Standard Query List",
    "difficulty": "easy"
  },
  "time_remaining_seconds": 87,
  "question_number": 2
}
```

> `time_remaining_seconds` counts down to the absolute deadline for this question.  
> If it reaches 0 when fetched, the question is auto-marked `NOT_ATTEMPTED` and the next question is returned.

**Submit answer request body:**
```json
{
  "session_question_id": 7,
  "selected_option": "A"
}
```

**Result response:**
```json
{
  "id": 4,
  "session_id": 9,
  "total_questions": 5,
  "correct_answers": 3,
  "wrong_answers": 1,
  "not_attempted": 1,
  "score": 3.0,
  "percentage": 60.0,
  "completed_at": "2026-06-17T13:25:30"
}
```

---

### Leaderboard

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/leaderboard/{quiz_id}` | None | Get ranked leaderboard for a quiz |

**Response:**
```json
{
  "quiz_id": 1,
  "quiz_title": "Quiz1",
  "entries": [
    {
      "rank": 1,
      "user_email": "alice@example.com",
      "score": 5.0,
      "percentage": 100.0,
      "time_taken": 87,
      "completed_at": "2026-06-17T13:23:00"
    }
  ]
}
```

---

### Participant

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/participant/status` | Participant | Verify token and return user info |
| GET | `/api/participant/dashboard` | Any logged-in user | Attempt history, rankings, upcoming registrations |

**Dashboard response includes:**
```json
{
  "email": "user@example.com",
  "total_attempts": 3,
  "active_quiz": null,
  "previous_attempts": [
    {
      "session_id": 5,
      "quiz_id": 1,
      "quiz_title": "Quiz1",
      "score": 4.0,
      "percentage": 80.0,
      "completed_at": "2026-06-17T13:28:00",
      "rank": 1
    }
  ],
  "average_score": 4.0,
  "registered_upcoming_quizzes": [
    {
      "quiz_id": 2,
      "title": "Advanced Python",
      "description": "Hard mode",
      "start_time": "2026-06-18T10:00:00",
      "end_time": "2026-06-18T10:15:00",
      "max_participants": 10,
      "registered_at": "2026-06-17T12:05:00"
    }
  ]
}
```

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

The app creates all tables automatically on startup. No migration command needed for fresh installs.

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

## Database Migration Notes

This project uses SQLAlchemy's `create_all` on startup — **new tables are created automatically**. However, **new columns on existing tables are not added automatically**. If you are upgrading an existing database (not a fresh install), run these SQL statements manually in psql or pgAdmin before restarting the app:

```sql
-- New columns on existing tables
ALTER TABLE quizzes ADD COLUMN IF NOT EXISTS start_time TIMESTAMP;
ALTER TABLE quizzes ADD COLUMN IF NOT EXISTS end_time TIMESTAMP;
ALTER TABLE quizzes ADD COLUMN IF NOT EXISTS max_participants INTEGER;
ALTER TABLE session_questions ADD COLUMN IF NOT EXISTS question_deadline TIMESTAMP;
```

The `quiz_registrations` table is new and will be created automatically on next startup.

---

## Security

- Passwords are hashed with **bcrypt** before storage — plain-text passwords are never saved
- All protected routes verify the JWT token on every request
- Admin routes additionally verify the user's role is `ADMIN`
- Registration endpoint uses `SELECT FOR UPDATE` row locking to prevent race conditions under concurrent seat requests
- SQL injection is prevented by SQLAlchemy's parameterized queries
- Input validation is enforced by Pydantic v2 on all request bodies
- Timezone-aware datetimes from clients are normalized to naive UTC before storage

---

**Built with FastAPI**
