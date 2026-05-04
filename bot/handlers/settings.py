from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler, CommandHandler, MessageHandler, filters
from telegram.constants import ParseMode
from bot.storage.database import get_user, update_user_setting, upsert_user

WAITING_TIME = 1

SETTING_MAP = {
    "set_news_time": ("news_time", "⏰ Введи время для новостей в формате HH:MM (например 08:30):"),
    "set_lc_time": ("leetcode_time", "⏰ Введи время для LeetCode задачи в формате HH:MM (например 19:00):"),
    "set_go_time": ("go_test_time", "⏰ Введи время для Go теста в формате HH:MM (например 20:00):"),
}


async def settings_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    await upsert_user(user.id, user.username or user.first_name)
    db_user = await get_user(user.id)

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(
            f"☀️ Новости: {db_user.news_time if db_user else '08:30'}",
            callback_data="set_news_time",
        )],
        [InlineKeyboardButton(
            f"📚 LeetCode: {db_user.leetcode_time if db_user else '19:00'}",
            callback_data="set_lc_time",
        )],
        [InlineKeyboardButton(
            f"🐹 Go тест: {db_user.go_test_time if db_user else '20:00'}",
            callback_data="set_go_time",
        )],
    ])

    await update.message.reply_text(
        "⚙️ *Настройки расписания*\n\n"
        "Нажми на пункт чтобы изменить время:",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=keyboard,
    )


async def settings_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()

    if query.data not in SETTING_MAP:
        return ConversationHandler.END

    field, prompt = SETTING_MAP[query.data]
    context.user_data["setting_field"] = field

    await query.message.reply_text(prompt, parse_mode=ParseMode.MARKDOWN)
    return WAITING_TIME


async def receive_time_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text.strip()
    field = context.user_data.get("setting_field")

    import re
    if not re.match(r"^\d{2}:\d{2}$", text):
        await update.message.reply_text(
            "❌ Неверный формат. Введи время как HH:MM (например 08:30):",
        )
        return WAITING_TIME

    h, m = map(int, text.split(":"))
    if not (0 <= h <= 23 and 0 <= m <= 59):
        await update.message.reply_text("❌ Недопустимое время. Попробуй ещё раз:")
        return WAITING_TIME

    await update_user_setting(update.effective_user.id, field, text)
    context.user_data.pop("setting_field", None)

    field_names = {
        "news_time": "☀️ Новости",
        "leetcode_time": "📚 LeetCode",
        "go_test_time": "🐹 Go тест",
    }
    label = field_names.get(field, field)
    await update.message.reply_text(
        f"✅ {label} — время обновлено на *{text}*\n\n"
        f"_Изменения вступят в силу при следующем запуске бота._",
        parse_mode=ParseMode.MARKDOWN,
    )
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text("❌ Отменено.")
    return ConversationHandler.END


def get_settings_conversation() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[],
        states={
            WAITING_TIME: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_time_input)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        per_message=False,
    )
