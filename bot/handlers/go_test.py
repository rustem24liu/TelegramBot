from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.constants import ParseMode
from bot.services.go_test_service import (
    SESSION_HEADER,
    get_daily_questions,
    start_session,
    get_session,
    end_session,
    answer_question,
    format_question_message,
    format_result_message,
    format_session_summary,
)
from bot.storage.database import upsert_user, save_go_test_result, update_streak
from bot.storage.models import GoTestResult


async def start_go_test(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    from_callback: bool = False,
) -> None:
    user = update.effective_user
    await upsert_user(user.id, user.username or user.first_name)

    reply_fn = update.callback_query.message.reply_text if from_callback else update.message.reply_text

    await reply_fn(SESSION_HEADER, parse_mode=ParseMode.HTML)

    questions, is_review = await get_daily_questions(user.id, count=3)
    start_session(user.id, questions)

    first_q = questions[0]
    message = format_question_message(first_q, 1, len(questions), is_review=is_review)

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(f"{['A','B','C','D'][i]}) {opt}", callback_data=f"go_answer:{i}")]
        for i, opt in enumerate(first_q["options"])
    ])

    await reply_fn(
        message,
        parse_mode=ParseMode.HTML,
        reply_markup=keyboard,
    )


async def go_test_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    answer_index = int(query.data.split(":")[1])

    session = get_session(user_id)
    if not session:
        await query.message.reply_text(
            "❌ Сессия устарела. Начни тест заново: /gotest",
        )
        return

    result = answer_question(user_id, answer_index)

    await save_go_test_result(
        GoTestResult(
            user_id=user_id,
            question_id=result["question_id"],
            question_topic=result["topic"],
            is_correct=result["is_correct"],
        )
    )

    await query.edit_message_reply_markup(reply_markup=None)

    result_msg = format_result_message(
        result["is_correct"],
        result["correct_option"],
        result["explanation"],
    )
    await query.message.reply_text(result_msg, parse_mode=ParseMode.HTML)

    if result["has_next"]:
        session = get_session(user_id)
        if session:
            idx = session["current_index"]
            next_q = session["questions"][idx]
            total = len(session["questions"])
            message = format_question_message(next_q, idx + 1, total)

            keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton(f"{['A','B','C','D'][i]}) {opt}", callback_data=f"go_answer:{i}")]
                for i, opt in enumerate(next_q["options"])
            ])

            await query.message.reply_text(
                message,
                parse_mode=ParseMode.HTML,
                reply_markup=keyboard,
            )
    else:
        session = get_session(user_id)
        if session:
            summary = format_session_summary(session)
            streak = await update_streak(user_id)
            end_session(user_id)

            await query.message.reply_text(
                summary + f"\n\n🔥 Streak: {streak} дн.",
                parse_mode=ParseMode.HTML,
            )
