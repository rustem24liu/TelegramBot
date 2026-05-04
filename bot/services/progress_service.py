from bot.storage.database import get_user_stats
from bot.storage.models import UserStats

LEVEL_THRESHOLDS = [0, 50, 150, 300, 500, 750, 1050, 1400, 1800, 2250, 2750]
LEVEL_NAMES = [
    "Новичок 🐣",
    "Ученик 📗",
    "Junior Dev 💻",
    "Middle Dev 🔧",
    "Senior Dev 🏗️",
    "Tech Lead 🦅",
    "Architect 🏛️",
    "Go Master 🐹",
    "Algorithm God ⚡",
    "Legend 🌟",
    "GOAT 🐐",
]


def calculate_level(xp: int) -> tuple[int, str, int, int]:
    level = 0
    for i, threshold in enumerate(LEVEL_THRESHOLDS):
        if xp >= threshold:
            level = i
        else:
            break

    level = min(level, len(LEVEL_NAMES) - 1)
    name = LEVEL_NAMES[level]

    current_threshold = LEVEL_THRESHOLDS[level]
    next_threshold = LEVEL_THRESHOLDS[level + 1] if level + 1 < len(LEVEL_THRESHOLDS) else xp + 1
    xp_in_level = xp - current_threshold
    xp_for_next = next_threshold - current_threshold

    return level, name, xp_in_level, xp_for_next


def format_progress_bar(current: int, total: int, length: int = 10) -> str:
    filled = int(length * current / total) if total else 0
    bar = "█" * filled + "░" * (length - filled)
    return f"[{bar}]"


async def format_stats_message(user_id: int) -> str:
    stats = await get_user_stats(user_id)
    if not stats:
        return "❌ Статистика не найдена. Введи /start для регистрации."

    level, level_name, xp_in_level, xp_for_next = calculate_level(stats.xp)
    xp_bar = format_progress_bar(xp_in_level, xp_for_next)

    go_accuracy = 0
    if stats.total_go_questions > 0:
        go_accuracy = int(stats.total_go_correct / stats.total_go_questions * 100)

    streak_emoji = "🔥" if stats.streak_days >= 3 else "📅"
    streak_msg = f"*{stats.streak_days}* дн." + (" 🔥" if stats.streak_days >= 7 else "")

    lines = [
        f"📊 *Твоя статистика*\n",
        f"🎮 *Уровень:* {level_name} (Lv.{level})",
        f"💎 *XP:* {stats.xp} ({xp_in_level}/{xp_for_next} до следующего)",
        f"  {xp_bar}\n",
        f"{streak_emoji} *Streak:* {streak_msg}",
        f"✅ *Решено задач:* {stats.total_leetcode_solved}",
        f"🧪 *Go тестов пройдено:* {stats.total_go_questions}",
        f"🎯 *Точность в тестах:* {go_accuracy}%\n",
    ]

    if stats.streak_days >= 30:
        lines.append("🏆 *Достижение:* Месяц без пропусков!")
    elif stats.streak_days >= 7:
        lines.append("🔥 *Достижение:* Неделя подряд!")
    if stats.total_leetcode_solved >= 10:
        lines.append("💪 *Достижение:* 10 задач решено!")
    if go_accuracy >= 80 and stats.total_go_questions >= 10:
        lines.append("🐹 *Достижение:* Go Expert!")

    lines.append("\n_Продолжай в том же духе!_ 💪")
    return "\n".join(lines)
