from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from telegram.constants import ParseMode

from bot.config import settings
from bot.services import leetcode_service
from bot.services import go_test_service
from bot.storage.database import get_all_active_users

(
    LC_TITLE,
    LC_DIFFICULTY,
    LC_TOPIC,
    LC_DESCRIPTION,
    LC_EXAMPLES,
    LC_HINT,
    LC_SOLUTION,
    GO_TOPIC,
    GO_QUESTION,
    GO_OPTIONS,
    GO_CORRECT,
    GO_EXPLANATION,
) = range(12)


def _is_admin(user_id: int) -> bool:
    return user_id == settings.ADMIN_USER_ID


async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_admin(update.effective_user.id):
        await update.message.reply_text("⛔ Эта команда доступна только администратору.")
        return

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("➕ Добавить LeetCode задачу", callback_data="admin_add_leetcode")],
        [InlineKeyboardButton("➕ Добавить Go вопрос", callback_data="admin_add_go")],
        [InlineKeyboardButton("📊 Статистика контента", callback_data="admin_stats")],
    ])
    await update.message.reply_text(
        "🛠 *Админ-панель*\n\nВыбери действие:",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=keyboard,
    )


async def admin_stats_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if not _is_admin(query.from_user.id):
        return

    problems = leetcode_service._load_problems()
    questions = go_test_service._load_questions()
    users = await get_all_active_users()

    by_diff = {"Easy": 0, "Medium": 0, "Hard": 0}
    for p in problems:
        by_diff[p["difficulty"]] = by_diff.get(p["difficulty"], 0) + 1

    topics = sorted(set(q["topic"] for q in questions))

    text = (
        "📊 *Статистика контента*\n\n"
        f"📚 LeetCode задач: *{len(problems)}* "
        f"(🟢 {by_diff.get('Easy', 0)} / 🟡 {by_diff.get('Medium', 0)} / 🔴 {by_diff.get('Hard', 0)})\n"
        f"🐹 Go вопросов: *{len(questions)}* по {len(topics)} темам\n"
        f"👥 Активных пользователей: *{len(users)}*"
    )
    await query.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)


async def admin_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.pop("admin_draft", None)
    await update.message.reply_text("❌ Добавление отменено.")
    return ConversationHandler.END


# ---------- LeetCode add flow ----------

async def start_add_leetcode(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    if not _is_admin(query.from_user.id):
        return ConversationHandler.END

    context.user_data["admin_draft"] = {}
    await query.message.reply_text("📝 Введи *название* задачи (например: Two Sum):", parse_mode=ParseMode.MARKDOWN)
    return LC_TITLE


async def lc_receive_title(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    title = update.message.text.strip()
    if not title:
        await update.message.reply_text("❌ Название не может быть пустым. Попробуй ещё раз:")
        return LC_TITLE

    context.user_data["admin_draft"]["title"] = title
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🟢 Easy", callback_data="admin_lc_diff:Easy"),
            InlineKeyboardButton("🟡 Medium", callback_data="admin_lc_diff:Medium"),
            InlineKeyboardButton("🔴 Hard", callback_data="admin_lc_diff:Hard"),
        ]
    ])
    await update.message.reply_text("Выбери сложность:", reply_markup=keyboard)
    return LC_DIFFICULTY


async def lc_receive_difficulty(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    difficulty = query.data.split(":", 1)[1]
    context.user_data["admin_draft"]["difficulty"] = difficulty
    await query.message.reply_text("🏷 Введи *тему* (например: Arrays, Strings, DP):", parse_mode=ParseMode.MARKDOWN)
    return LC_TOPIC


async def lc_receive_topic(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    topic = update.message.text.strip()
    if not topic:
        await update.message.reply_text("❌ Тема не может быть пустой. Попробуй ещё раз:")
        return LC_TOPIC

    context.user_data["admin_draft"]["topic"] = topic
    await update.message.reply_text("📄 Введи *описание* задачи:", parse_mode=ParseMode.MARKDOWN)
    return LC_DESCRIPTION


async def lc_receive_description(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    description = update.message.text.strip()
    if not description:
        await update.message.reply_text("❌ Описание не может быть пустым. Попробуй ещё раз:")
        return LC_DESCRIPTION

    context.user_data["admin_draft"]["description"] = description
    await update.message.reply_text(
        "📋 Введи *примеры* (каждый пример на отдельной строке, "
        "несколько примеров разделяй строкой `---`).\n\n"
        "Или отправь `-`, чтобы пропустить.",
        parse_mode=ParseMode.MARKDOWN,
    )
    return LC_EXAMPLES


async def lc_receive_examples(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text.strip()
    examples = [] if text == "-" else [e.strip() for e in text.split("---") if e.strip()]
    context.user_data["admin_draft"]["examples"] = examples
    await update.message.reply_text("💡 Введи *подсказку*:", parse_mode=ParseMode.MARKDOWN)
    return LC_HINT


async def lc_receive_hint(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    hint = update.message.text.strip()
    if not hint:
        await update.message.reply_text("❌ Подсказка не может быть пустой. Попробуй ещё раз:")
        return LC_HINT

    context.user_data["admin_draft"]["hint"] = hint
    await update.message.reply_text("✅ Введи *идею решения*:", parse_mode=ParseMode.MARKDOWN)
    return LC_SOLUTION


async def lc_receive_solution(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    solution_idea = update.message.text.strip()
    if not solution_idea:
        await update.message.reply_text("❌ Идея решения не может быть пустой. Попробуй ещё раз:")
        return LC_SOLUTION

    draft = context.user_data.pop("admin_draft")
    draft["solution_idea"] = solution_idea
    problem = leetcode_service.add_problem(**draft)

    await update.message.reply_text(
        f"✅ Задача *#{problem['id']} {problem['title']}* добавлена!",
        parse_mode=ParseMode.MARKDOWN,
    )
    return ConversationHandler.END


# ---------- Go question add flow ----------

async def start_add_go(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    if not _is_admin(query.from_user.id):
        return ConversationHandler.END

    context.user_data["admin_draft"] = {}
    await query.message.reply_text(
        "🏷 Введи *тему* вопроса (например: goroutines, channels, syntax):",
        parse_mode=ParseMode.MARKDOWN,
    )
    return GO_TOPIC


async def go_receive_topic(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    topic = update.message.text.strip()
    if not topic:
        await update.message.reply_text("❌ Тема не может быть пустой. Попробуй ещё раз:")
        return GO_TOPIC

    context.user_data["admin_draft"]["topic"] = topic
    await update.message.reply_text(
        "❓ Введи текст *вопроса* (код можно оборачивать в тройные бэктики ```):",
        parse_mode=ParseMode.MARKDOWN,
    )
    return GO_QUESTION


async def go_receive_question(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    question = update.message.text.strip()
    if not question:
        await update.message.reply_text("❌ Вопрос не может быть пустым. Попробуй ещё раз:")
        return GO_QUESTION

    context.user_data["admin_draft"]["question"] = question
    await update.message.reply_text(
        "🔤 Введи 4 варианта ответа, каждый на отдельной строке:",
    )
    return GO_OPTIONS


async def go_receive_options(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    options = [line.strip() for line in update.message.text.strip().splitlines() if line.strip()]
    if len(options) != 4:
        await update.message.reply_text(
            f"❌ Нужно ровно 4 варианта, получено {len(options)}. Введи 4 варианта, каждый на отдельной строке:",
        )
        return GO_OPTIONS

    context.user_data["admin_draft"]["options"] = options
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(f"{['A', 'B', 'C', 'D'][i]}) {opt[:30]}", callback_data=f"admin_go_correct:{i}")]
        for i, opt in enumerate(options)
    ])
    await update.message.reply_text("Какой вариант правильный?", reply_markup=keyboard)
    return GO_CORRECT


async def go_receive_correct(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    correct = int(query.data.split(":", 1)[1])
    context.user_data["admin_draft"]["correct"] = correct
    await query.message.reply_text("💡 Введи *объяснение* правильного ответа:", parse_mode=ParseMode.MARKDOWN)
    return GO_EXPLANATION


async def go_receive_explanation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    explanation = update.message.text.strip()
    if not explanation:
        await update.message.reply_text("❌ Объяснение не может быть пустым. Попробуй ещё раз:")
        return GO_EXPLANATION

    draft = context.user_data.pop("admin_draft")
    draft["explanation"] = explanation
    question = go_test_service.add_question(**draft)

    await update.message.reply_text(
        f"✅ Вопрос *#{question['id']}* по теме `{question['topic']}` добавлен!",
        parse_mode=ParseMode.MARKDOWN,
    )
    return ConversationHandler.END
