import json
import random
from pathlib import Path
from dataclasses import dataclass
from typing import Optional
from bot.storage.database import get_solved_problem_ids, get_content_sent_map, record_content_sent

DATA_PATH = Path("data/leetcode_problems.json")

SESSION_HEADER = "💻 ━━━━━━━━━━━━━━\n📚 *LeetCode — задача дня*"

_problems: list[dict] = []


def _load_problems() -> list[dict]:
    global _problems
    if not _problems:
        with open(DATA_PATH, encoding="utf-8") as f:
            _problems = json.load(f)
    return _problems


DIFFICULTY_ORDER = {"Easy": 0, "Medium": 1, "Hard": 2}

XP_BY_DIFFICULTY = {"Easy": 10, "Medium": 20, "Hard": 35}


async def get_daily_problem(user_id: int) -> tuple[Optional[dict], bool]:
    """Returns (problem, is_review). is_review=True means all problems are
    already solved and we're recycling the least-recently-sent one."""
    problems = _load_problems()
    if not problems:
        return None, False

    solved_ids = await get_solved_problem_ids(user_id)
    sent_map = await get_content_sent_map(user_id, "leetcode")

    unsolved = [p for p in problems if p["id"] not in solved_ids]
    is_review = not unsolved

    if is_review:
        pool = problems
    else:
        # weight toward easier problems first
        easy = [p for p in unsolved if p["difficulty"] == "Easy"]
        medium = [p for p in unsolved if p["difficulty"] == "Medium"]
        hard = [p for p in unsolved if p["difficulty"] == "Hard"]

        solved_count = len(solved_ids)
        if solved_count < 5:
            pool = easy or medium or hard
        elif solved_count < 10:
            pool = (easy + medium) or hard
        else:
            pool = easy + medium + hard
        pool = pool or unsolved

    never_sent = [p for p in pool if p["id"] not in sent_map]
    if never_sent:
        problem = random.choice(never_sent)
    else:
        problem = min(pool, key=lambda p: sent_map.get(p["id"], ""))

    await record_content_sent(user_id, "leetcode", problem["id"])
    return problem, is_review


def format_problem_message(problem: dict, is_review: bool = False) -> str:
    diff_emoji = {"Easy": "🟢", "Medium": "🟡", "Hard": "🔴"}.get(problem["difficulty"], "⚪")
    xp = XP_BY_DIFFICULTY.get(problem["difficulty"], 10)

    lines = [f"📚 *Задача дня: LeetCode*\n"]
    if is_review:
        lines.append("🔁 _Ты прошёл все задачи! Повторяем то, что было давнее всего:_\n")
    lines += [
        f"{diff_emoji} *{problem['title']}* — {problem['difficulty']}",
        f"🏷 Тема: `{problem['topic']}`",
        f"💎 XP за решение: +{xp}\n",
        f"*Описание:*",
        f"{problem['description']}\n",
    ]

    if problem.get("examples"):
        lines.append("*Примеры:*")
        for ex in problem["examples"][:2]:
            lines.append(f"```\n{ex}\n```")

    lines.append("\n━━━━━━━━━━━━━━")
    lines.append("Используй кнопки ниже после решения 👇")
    return "\n".join(lines)


def format_hint_message(problem: dict) -> str:
    return f"💡 *Подсказка:*\n\n{problem['hint']}"


def format_solution_message(problem: dict) -> str:
    return (
        f"✅ *Идея решения для «{problem['title']}»:*\n\n"
        f"{problem['solution_idea']}\n\n"
        f"_Попробуй реализовать самостоятельно, прежде чем смотреть готовые решения!_"
    )


def get_all_topics() -> list[str]:
    problems = _load_problems()
    return sorted(set(p["topic"] for p in problems))


def add_problem(
    title: str,
    difficulty: str,
    topic: str,
    description: str,
    hint: str,
    solution_idea: str,
    examples: Optional[list[str]] = None,
) -> dict:
    problems = _load_problems()
    new_id = max((p["id"] for p in problems), default=0) + 1
    problem = {
        "id": new_id,
        "title": title,
        "difficulty": difficulty,
        "topic": topic,
        "description": description,
        "examples": examples or [],
        "hint": hint,
        "solution_idea": solution_idea,
    }
    problems.append(problem)
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(problems, f, ensure_ascii=False, indent=2)
    return problem
