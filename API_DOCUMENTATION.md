# QuizPlatform API Documentation

## Overview
QuizPlatform is a comprehensive quiz management and scoring system built with FastAPI. It provides endpoints for user authentication, quiz management, quiz taking, and performance tracking.

## Base URL
```
http://localhost:8000/api
```

## Authentication
All endpoints except `/auth/register`, `/auth/login`, and `/quizzes/*` require JWT Bearer token authentication.

### Obtaining a Token
1. Register: `POST /auth/register`
2. Login: `POST /auth/login`
3. Use returned `access_token` with header: `Authorization: Bearer <token>`

## API Endpoints

### Authentication Endpoints

#### Register User
```
POST /auth/register
```
Create a new user account.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "securepass123"
}
```

**Response:** 201 Created
```json
{
  "id": 1,
  "email": "user@example.com",
  "role": "PARTICIPANT"
}
```

#### Login
```
POST /auth/login
```
Authenticate and receive JWT token.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "securepass123"
}
```

**Response:** 200 OK
```json
{
  "access_token": "eyJhbGc...",
  "token_type": "bearer"
}
```

---

### Quiz Management Endpoints (Admin Only)

#### Create Quiz
```
POST /admin/quizzes
```
Create a new quiz (Admin only).

**Request Body:**
```json
{
  "title": "Python Basics",
  "description": "Learn Python fundamentals",
  "active": true
}
```

**Response:** 201 Created
```json
{
  "id": 1,
  "title": "Python Basics",
  "description": "Learn Python fundamentals",
  "active": true,
  "created_by_id": 1
}
```

#### List All Quizzes
```
GET /admin/quizzes
```
Get all quizzes (Admin only).

**Response:** 200 OK
```json
[
  {
    "id": 1,
    "title": "Python Basics",
    "description": "Learn Python fundamentals",
    "active": true
  }
]
```

#### Update Quiz
```
PUT /admin/quizzes/{quiz_id}
```
Update quiz details (Admin only).

#### Delete Quiz
```
DELETE /admin/quizzes/{quiz_id}
```
Delete a quiz (Admin only).

---

### Question Management Endpoints (Admin Only)

#### Create Question
```
POST /admin/questions
```
Add a question to a quiz (Admin only).

**Request Body:**
```json
{
  "quiz_id": 1,
  "text": "What is Python?",
  "option_a": "A programming language",
  "option_b": "A snake",
  "option_c": "A framework",
  "option_d": "None of the above",
  "correct_option": "A",
  "difficulty": "easy"
}
```

#### Update Question
```
PUT /admin/questions/{question_id}
```
Update question details (Admin only).

#### Delete Question
```
DELETE /admin/questions/{question_id}
```
Remove a question (Admin only).

---

### Admin Dashboard

#### Get Dashboard Metrics
```
GET /admin/dashboard
```
Get platform-wide statistics (Admin only).

**Response:** 200 OK
```json
{
  "total_users": 150,
  "total_quizzes": 10,
  "total_questions": 200,
  "active_sessions": 5,
  "completed_sessions": 450
}
```

---

### Public Quiz Endpoints

#### List Active Quizzes
```
GET /quizzes
```
Browse all active quizzes (Public).

**Response:** 200 OK
```json
[
  {
    "id": 1,
    "title": "Python Basics",
    "description": "Learn Python fundamentals",
    "active": true
  }
]
```

#### Get Quiz Details
```
GET /quizzes/{quiz_id}
```
Get details of a specific active quiz (Public).

---

### Quiz Taking Endpoints

#### Start Quiz Session
```
POST /quiz/start/{quiz_id}
```
Begin a quiz session with 5 randomly selected questions.

**Response:** 201 Created
```json
{
  "id": 5,
  "quiz_id": 1,
  "user_id": 10,
  "started_at": "2024-01-15T10:30:00",
  "completed": false
}
```

#### Get Current Question
```
GET /quiz/question/{session_id}
```
Retrieve the current question without showing the correct answer.

**Response:** 200 OK
```json
{
  "session_question_id": 1,
  "question_number": 1,
  "text": "What is Python?",
  "option_a": "A programming language",
  "option_b": "A snake",
  "option_c": "A framework",
  "option_d": "None of the above",
  "remaining_time": 28
}
```

#### Submit Answer
```
POST /quiz/answer
```
Submit an answer to the current question.

**Request Body:**
```json
{
  "session_question_id": 1,
  "selected_option": "A"
}
```

**Response:** 200 OK
```json
{
  "id": 1,
  "session_id": 5,
  "question_id": 10,
  "selected_option": "A",
  "correct": true,
  "time_taken": 15
}
```

#### Auto-Skip Question
```
POST /quiz/auto-skip/{session_id}
```
Mark timed-out questions as NOT_ATTEMPTED.

#### Complete Quiz
```
POST /quiz/complete/{session_id}
```
Submit quiz for scoring and generate results.

**Response:** 200 OK
```json
{
  "id": 1,
  "session_id": 5,
  "total_questions": 5,
  "correct_answers": 4,
  "wrong_answers": 1,
  "not_attempted": 0,
  "score": 80.0,
  "percentage": 80.0,
  "completed_at": "2024-01-15T10:35:00"
}
```

#### Get Quiz Result
```
GET /quiz/result/{session_id}
```
Retrieve the result of a completed quiz session.

---

### Leaderboard Endpoints

#### Get Quiz Leaderboard
```
GET /leaderboard/{quiz_id}
```
View top performers for a specific quiz.

**Response:** 200 OK
```json
{
  "quiz_id": 1,
  "quiz_title": "Python Basics",
  "entries": [
    {
      "rank": 1,
      "user_email": "top@example.com",
      "score": 100.0,
      "percentage": 100.0,
      "time_taken": 180,
      "completed_at": "2024-01-15T10:35:00"
    },
    {
      "rank": 2,
      "user_email": "second@example.com",
      "score": 80.0,
      "percentage": 80.0,
      "time_taken": 240,
      "completed_at": "2024-01-15T10:40:00"
    }
  ]
}
```

---

### Participant Dashboard

#### Get Participant Dashboard
```
GET /participant/dashboard
```
View user's quiz attempt history and rankings.

**Response:** 200 OK
```json
{
  "email": "user@example.com",
  "total_attempts": 3,
  "average_score": 75.5,
  "active_quiz": {
    "session_id": 10,
    "quiz_id": 5,
    "started_at": "2024-01-15T11:00:00"
  },
  "previous_attempts": [
    {
      "session_id": 5,
      "quiz_id": 1,
      "quiz_title": "Python Basics",
      "score": 80.0,
      "percentage": 80.0,
      "rank": 15,
      "completed_at": "2024-01-15T10:35:00"
    }
  ]
}
```

---

### Participant Status

#### Get User Status
```
GET /participant/status
```
Get current user information.

**Response:** 200 OK
```json
{
  "id": 10,
  "email": "user@example.com",
  "role": "PARTICIPANT"
}
```

---

## Error Responses

All error responses follow this format:

```json
{
  "detail": "Error message describing what went wrong"
}
```

### Common Status Codes
- `200 OK` - Request successful
- `201 Created` - Resource created successfully
- `204 No Content` - Successful deletion
- `400 Bad Request` - Invalid request data
- `401 Unauthorized` - Missing or invalid token
- `403 Forbidden` - Insufficient permissions
- `404 Not Found` - Resource not found
- `422 Unprocessable Entity` - Validation error
- `500 Internal Server Error` - Server error

---

## Interactive API Documentation

Access the interactive Swagger UI at:
```
http://localhost:8000/docs
```

Or ReDoc documentation at:
```
http://localhost:8000/redoc
```

---

## Rate Limits & Timeouts

- **Question Timeout:** 30 seconds per question
- **Token Expiration:** 120 minutes (2 hours)
- **Database Connection Pool:** Up to 10 connections

---

## Deployment

### Using Docker
```bash
docker-compose up -d
```

### Production
```bash
docker-compose -f docker-compose.prod.yml up -d
```

Access API at: `http://localhost:8000/api`
