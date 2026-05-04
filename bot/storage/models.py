from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class User:
    user_id: int
    username: str
    timezone: str = "Asia/Almaty"
    news_time: str = "08:30"
    leetcode_time: str = "19:00"
    go_test_time: str = "20:00"
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class LeetCodeProgress:
    user_id: int
    problem_id: int
    problem_title: str
    difficulty: str
    solved: bool = False
    time_spent_min: Optional[int] = None
    solved_at: Optional[datetime] = None
    sent_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class GoTestResult:
    user_id: int
    question_id: int
    question_topic: str
    is_correct: bool
    answered_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class UserStats:
    user_id: int
    streak_days: int = 0
    last_activity_date: Optional[str] = None
    total_leetcode_solved: int = 0
    total_go_questions: int = 0
    total_go_correct: int = 0
    xp: int = 0
    level: int = 1
