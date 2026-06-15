from datetime import datetime, timedelta

QUESTION_TIMEOUT_SECONDS = 30


def is_question_timeout(shown_at: datetime) -> bool:
    """Check if question has exceeded 30 second timeout."""
    elapsed = (datetime.utcnow() - shown_at).total_seconds()
    return elapsed > QUESTION_TIMEOUT_SECONDS


def get_remaining_time(shown_at: datetime) -> int:
    """Get remaining time in seconds for a question."""
    elapsed = (datetime.utcnow() - shown_at).total_seconds()
    remaining = max(0, QUESTION_TIMEOUT_SECONDS - int(elapsed))
    return remaining


def get_time_taken(shown_at: datetime, answered_at: datetime) -> int:
    """Calculate time taken to answer a question in seconds."""
    time_diff = (answered_at - shown_at).total_seconds()
    return max(0, min(int(time_diff), QUESTION_TIMEOUT_SECONDS))
