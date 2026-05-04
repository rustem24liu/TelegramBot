import json
import random
from pathlib import Path
from dataclasses import dataclass
from typing import Optional
from bot.storage.database import get_solved_problem_ids

DATA_PATH = Path("data/leetcode_problems.json")

_problems: list[dict] = []


def _load_problems() -> list[dict]:
    global _problems
    if not _problems:
        with open(DATA_PATH, encoding="utf-8") as f:
            _problems = json.load(f)
    return _problems


DIFFICULTY_ORDER = {"Easy": 0, "Medium": 1, "Hard": 2}

XP_BY_DIFFICULTY = {"Easy": 10, "Medium": 20, "Hard": 35}


async def get_daily_problem(user_id: int) -> Optional[dict]:
    problems = _load_problems()
    solved_ids = await get_solved_problem_ids(user_id)

    unsolved = [p for p in problems if p["id"] not in solved_ids]
    if not unsolved:
        return random.choice(problems)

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

    return random.choice(pool) if pool else random.choice(problems)


def format_problem_message(problem: dict) -> str:
    diff_emoji = {"Easy": "🟢", "Medium": "🟡", "Hard": "🔴"}.get(problem["difficulty"], "⚪")
    xp = XP_BY_DIFFICULTY.get(problem["difficulty"], 10)

    lines = [
        f"📚 *Задача дня: LeetCode*\n",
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
