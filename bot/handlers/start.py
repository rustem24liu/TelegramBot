from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.constants import ParseMode
from bot.storage.database import upsert_user


HELP_TEXT = """
🤖 *Твой личный IT-тренер*

*Что я умею:*

☀️ /news — Утренние новости (IT/Tech)
📚 /leetcode — Задача дня по алгоритмам
🐹 /gotest — Ежедневный тест по Go
📊 /stats — Твоя статистика и прогресс
⚙️ /settings — Настройки расписания

*Расписание (по умолчанию):*
• 08:30 — Утренние новости
• 19:00 — Задача LeetCode
• 20:00 — Тест по Go
• 21:00 — Напоминание (если пропустил)

*Геймификация:*
• +10 XP за решённую задачу Easy
• +20 XP за Medium
• +35 XP за Hard
• +5 XP за правильный ответ в тесте
• 🔥 Streak за ежедневную активность
"""


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    await upsert_user(user.id, user.username or user.first_name)

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("☀️ Новости", callback_data="menu_news"),
            InlineKeyboardButton("📚 LeetCode", callback_data="menu_leetcode"),
        ],
        [
            InlineKeyboardButton("🐹 Go тест", callback_data="menu_gotest"),
            InlineKeyboardButton("📊 Статистика", callback_data="menu_stats"),
        ],
        [InlineKeyboardButton("⚙️ Настройки", callback_data="menu_settings")],
    ])

    await update.message.reply_text(
        f"👋 Привет, *{user.first_name}*!\n\n"
        "Я твой личный IT-тренер. Каждый день буду присылать:\n"
        "• ☀️ Утренние tech-новости\n"
        "• 📚 Задачу по алгоритмам (LeetCode)\n"
        "• 🐹 Тест по языку Go\n\n"
        "Используй кнопки меню или команды ниже 👇",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=keyboard,
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(HELP_TEXT, parse_mode=ParseMode.MARKDOWN)


async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    routes = {
        "menu_news": news_shortcut,
        "menu_leetcode": leetcode_shortcut,
        "menu_gotest": gotest_shortcut,
        "menu_stats": stats_shortcut,
    }

    handler = routes.get(query.data)
    if handler:
        await handler(update, context)


async def news_shortcut(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from bot.handlers.news import send_news
    await send_news(update, context, from_callback=True)


async def leetcode_shortcut(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from bot.handlers.leetcode import send_leetcode_task
    await send_leetcode_task(update, context, from_callback=True)


async def gotest_shortcut(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from bot.handlers.go_test import start_go_test
    await start_go_test(update, context, from_callback=True)


async def stats_shortcut(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from bot.handlers.progress import stats_command
    await stats_command(update, context, from_callback=True)
