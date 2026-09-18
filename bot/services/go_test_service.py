import html as html_lib
import json
import random
import re
from pathlib import Path
from typing import Optional
from bot.storage.database import get_content_sent_map, record_content_sent

DATA_PATH = Path("data/go_questions.json")

SESSION_HEADER = "🧪 ━━━━━━━━━━━━━━\n🐹 <b>Go тест дня</b>"

_questions: list[dict] = []

# session state: user_id -> current quiz state
_active_sessions: dict[int, dict] = {}


def _load_questions() -> list[dict]:
    global _questions
    if not _questions:
        with open(DATA_PATH, encoding="utf-8") as f:
            _questions = json.load(f)
    return _questions


async def get_daily_questions(user_id: int, count: int = 3) -> tuple[list[dict], bool]:
    """Returns (questions, is_review). is_review=True means the user has seen
    every question at least once and we're recycling the least-recently-sent ones."""
    questions = _load_questions()
    sent_map = await get_content_sent_map(user_id, "go_question")

    unseen = [q for q in questions if q["id"] not in sent_map]
    pool = unseen if unseen else questions

    topics = list({q["topic"] for q in pool})
    selected = []

    for topic in random.sample(topics, min(count, len(topics))):
        topic_qs = [q for q in pool if q["topic"] == topic]
        selected.append(random.choice(topic_qs))

    while len(selected) < count:
        remaining = [q for q in pool if q not in selected]
        if not remaining:
            remaining = [q for q in questions if q not in selected]
        if not remaining:
            break
        # prefer the least-recently-sent question when padding out the set
        remaining.sort(key=lambda q: sent_map.get(q["id"], ""))
        selected.append(remaining[0])

    selected = selected[:count]
    is_review = any(q["id"] in sent_map for q in selected)

    for q in selected:
        await record_content_sent(user_id, "go_question", q["id"])

    return selected, is_review


def start_session(user_id: int, questions: list[dict]) -> None:
    _active_sessions[user_id] = {
        "questions": questions,
        "current_index": 0,
        "correct": 0,
        "answers": [],
    }


def get_session(user_id: int) -> Optional[dict]:
    return _active_sessions.get(user_id)


def end_session(user_id: int) -> None:
    _active_sessions.pop(user_id, None)


def answer_question(user_id: int, answer_index: int) -> dict:
    session = _active_sessions.get(user_id)
    if not session:
        return {"error": "No active session"}

    idx = session["current_index"]
    question = session["questions"][idx]
    is_correct = answer_index == question["correct"]

    if is_correct:
        session["correct"] += 1

    session["answers"].append({
        "question_id": question["id"],
        "topic": question["topic"],
        "is_correct": is_correct,
    })
    session["current_index"] += 1

    return {
        "is_correct": is_correct,
        "correct_option": question["options"][question["correct"]],
        "explanation": question["explanation"],
        "has_next": session["current_index"] < len(session["questions"]),
        "question_id": question["id"],
        "topic": question["topic"],
    }


def add_question(topic: str, question: str, options: list[str], correct: int, explanation: str) -> dict:
    questions = _load_questions()
    new_id = max((q["id"] for q in questions), default=0) + 1
    item = {
        "id": new_id,
        "topic": topic,
        "question": question,
        "options": options,
        "correct": correct,
        "explanation": explanation,
    }
    questions.append(item)
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(questions, f, ensure_ascii=False, indent=2)
    return item


def _to_html(text: str) -> str:
    """Convert backtick code notation to HTML, escape everything else."""
    # Handle triple-backtick code blocks
    def replace_block(m: re.Match) -> str:
        return f"<pre><code>{html_lib.escape(m.group(1).strip())}</code></pre>"

    text = re.sub(r"```(?:\w+)?\n?(.*?)```", replace_block, text, flags=re.DOTALL)

    # Split on single-backtick spans; escape plain text, wrap code in <code>
    parts = re.split(r"(`[^`]+`)", text)
    result = []
    for part in parts:
        if part.startswith("`") and part.endswith("`") and len(part) > 2:
            result.append(f"<code>{html_lib.escape(part[1:-1])}</code>")
        elif part.startswith("<pre>"):
            result.append(part)  # already converted block
        else:
            result.append(html_lib.escape(part))
    return "".join(result)


def format_question_message(question: dict, num: int, total: int, is_review: bool = False) -> str:
    topic_emoji = {
        "syntax": "📝",
        "data_types": "🔢",
        "concurrency": "⚡",
        "channels": "📡",
        "interfaces": "🔌",
        "error_handling": "🛡️",
        "goroutines": "🔄",
        "best_practices": "⭐",
    }.get(question["topic"], "🐹")

    lines = [f"🧪 <b>Go тест — Вопрос {num}/{total}</b>\n"]
    if is_review and num == 1:
        lines.append("🔁 <i>Ты ответил на все вопросы! Повторяем то, что было давнее всего:</i>\n")
    lines += [
        f"{topic_emoji} Тема: <code>{html_lib.escape(question['topic'])}</code>\n",
        _to_html(question["question"]),
    ]
    return "\n".join(lines)


def format_result_message(is_correct: bool, correct_option: str, explanation: str) -> str:
    if is_correct:
        header = "✅ <b>Правильно!</b>"
    else:
        header = f"❌ <b>Неверно!</b>\nПравильный ответ: {_to_html(correct_option)}"

    return f"{header}\n\n💡 <b>Объяснение:</b>\n{_to_html(explanation)}"


def format_session_summary(session: dict) -> str:
    total = len(session["questions"])
    correct = session["correct"]
    percent = int(correct / total * 100) if total else 0

    if percent >= 80:
        emoji = "🏆"
        comment = "Отличный результат! Ты хорошо знаешь Go!"
    elif percent >= 60:
        emoji = "👍"
        comment = "Неплохо! Продолжай практиковаться."
    else:
        emoji = "📖"
        comment = "Есть над чем поработать. Повтори темы, в которых ошибся."

    topic_stats = {}
    for ans in session["answers"]:
        t = ans["topic"]
        if t not in topic_stats:
            topic_stats[t] = {"correct": 0, "total": 0}
        topic_stats[t]["total"] += 1
        if ans["is_correct"]:
            topic_stats[t]["correct"] += 1

    lines = [
        f"{emoji} <b>Результат теста по Go</b>\n",
        f"Правильных ответов: <b>{correct}/{total}</b> ({percent}%)\n",
        f"<i>{html_lib.escape(comment)}</i>\n",
        "📊 <b>По темам:</b>",
    ]
    for topic, stats in topic_stats.items():
        icon = "✅" if stats["correct"] == stats["total"] else "⚠️"
        lines.append(f"{icon} <code>{html_lib.escape(topic)}</code>: {stats['correct']}/{stats['total']}")

    xp = correct * 5 + (1 if correct < total else 0)
    lines.append(f"\n💎 Получено XP: +{xp}")
    return "\n".join(lines)
