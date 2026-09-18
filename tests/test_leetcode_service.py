from bot.services import leetcode_service
from bot.storage.database import mark_leetcode_solved


async def test_fresh_user_gets_easy_problem_not_review(db):
    problem, is_review = await leetcode_service.get_daily_problem(user_id=1)
    assert is_review is False
    assert problem["difficulty"] == "Easy"


async def test_all_solved_triggers_review_mode(db):
    problems = leetcode_service._load_problems()
    for p in problems:
        await mark_leetcode_solved(user_id=2, problem_id=p["id"])

    problem, is_review = await leetcode_service.get_daily_problem(user_id=2)
    assert is_review is True
    assert problem is not None


async def test_review_mode_does_not_repeat_immediately(db):
    problems = leetcode_service._load_problems()
    for p in problems:
        await mark_leetcode_solved(user_id=3, problem_id=p["id"])

    first, _ = await leetcode_service.get_daily_problem(user_id=3)
    second, _ = await leetcode_service.get_daily_problem(user_id=3)

    assert first["id"] != second["id"]


async def test_no_problems_returns_none(db, monkeypatch):
    monkeypatch.setattr(leetcode_service, "_load_problems", lambda: [])
    problem, is_review = await leetcode_service.get_daily_problem(user_id=4)
    assert problem is None
    assert is_review is False


def test_format_problem_message_marks_review():
    problem = {
        "title": "Two Sum",
        "difficulty": "Easy",
        "topic": "Arrays",
        "description": "desc",
        "examples": [],
    }
    msg = leetcode_service.format_problem_message(problem, is_review=True)
    assert "Повторяем" in msg

    msg_no_review = leetcode_service.format_problem_message(problem, is_review=False)
    assert "Повторяем" not in msg_no_review
