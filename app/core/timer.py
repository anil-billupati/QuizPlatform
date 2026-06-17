from datetime import datetime, timedelta

QUESTION_TIMEOUT_SECONDS = 30


def is_question_timeout(shown_at: datetime) -> bool:
    elapsed = (datetime.utcnow() - shown_at).total_seconds()
    return elapsed > QUESTION_TIMEOUT_SECONDS


def get_remaining_time(shown_at: datetime) -> int:
    elapsed = (datetime.utcnow() - shown_at).total_seconds()
    remaining = max(0, QUESTION_TIMEOUT_SECONDS - int(elapsed))
    return remaining


def get_time_taken(shown_at: datetime, answered_at: datetime) -> int:
    time_diff = (answered_at - shown_at).total_seconds()
    return max(0, min(int(time_diff), QUESTION_TIMEOUT_SECONDS))


def get_remaining_time_from_deadline(question_deadline: datetime) -> int:
    remaining = (question_deadline - datetime.utcnow()).total_seconds()
    return max(0, int(remaining))


def is_deadline_passed(question_deadline: datetime) -> bool:
    return datetime.utcnow() > question_deadline
