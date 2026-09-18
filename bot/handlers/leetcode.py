from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.constants import ParseMode
from bot.services.leetcode_service import (
    SESSION_HEADER,
    XP_BY_DIFFICULTY,
    get_daily_problem,
    format_problem_message,
    format_hint_message,
    format_solution_message,
    _load_problems,
)
from bot.storage.database import (
    upsert_user,
    mark_leetcode_solved,
    update_streak,
)


async def send_leetcode_task(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    from_callback: bool = False,
) -> None:
    user = update.effective_user
    await upsert_user(user.id, user.username or user.first_name)

    reply_fn = update.callback_query.message.reply_text if from_callback else update.message.reply_text

    problem, is_review = await get_daily_problem(user.id)
    if not problem:
        await reply_fn("😔 Задачи закончились! Скоро добавим новые.")
        return

    await reply_fn(SESSION_HEADER, parse_mode=ParseMode.MARKDOWN)

    message = format_problem_message(problem, is_review=is_review)
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Решил!", callback_data=f"lc_solved:{problem['id']}"),
            InlineKeyboardButton("❌ Не решил", callback_data=f"lc_skip:{problem['id']}"),
        ],
        [
            InlineKeyboardButton("💡 Подсказка", callback_data=f"lc_hint:{problem['id']}"),
            InlineKeyboardButton("📖 Идея решения", callback_data=f"lc_solution:{problem['id']}"),
        ],
    ])

    await reply_fn(
        message,
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=keyboard,
    )


async def leetcode_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    data = query.data
    action, problem_id_str = data.split(":", 1)
    problem_id = int(problem_id_str)
    user_id = query.from_user.id

    problems = _load_problems()
    problem = next((p for p in problems if p["id"] == problem_id), None)

    if action == "lc_solved":
        diff = problem["difficulty"] if problem else "Easy"
        xp = XP_BY_DIFFICULTY.get(diff, 10)

        await mark_leetcode_solved(
            user_id,
            problem_id,
            problem_title=problem["title"] if problem else "",
            difficulty=diff,
            xp_gain=xp,
        )
        streak = await update_streak(user_id)

        await query.edit_message_reply_markup(reply_markup=None)
        await query.message.reply_text(
            f"🎉 *Отличная работа!*\n\n"
            f"✅ Задача *{problem['title']}* решена!\n"
            f"💎 +{xp} XP\n"
            f"🔥 Streak: {streak} дн.",
            parse_mode=ParseMode.MARKDOWN,
        )

    elif action == "lc_skip":
        await query.edit_message_reply_markup(reply_markup=None)
        await query.message.reply_text(
            f"😔 Задача отложена.\n\n"
            f"💡 Попробуй посмотреть подсказку командой /leetcode и нажав «Подсказка».\n"
            f"Не сдавайся — в следующий раз получится! 💪",
            parse_mode=ParseMode.MARKDOWN,
        )

    elif action == "lc_hint":
        if not problem:
            await query.answer("Задача не найдена", show_alert=True)
            return
        await query.message.reply_text(
            format_hint_message(problem),
            parse_mode=ParseMode.MARKDOWN,
        )

    elif action == "lc_solution":
        if not problem:
            await query.answer("Задача не найдена", show_alert=True)
            return
        await query.message.reply_text(
            format_solution_message(problem),
            parse_mode=ParseMode.MARKDOWN,
        )
