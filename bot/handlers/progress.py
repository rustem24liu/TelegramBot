from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode
from bot.services.progress_service import format_stats_message
from bot.storage.database import upsert_user


async def stats_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    from_callback: bool = False,
) -> None:
    user = update.effective_user
    await upsert_user(user.id, user.username or user.first_name)

    reply_fn = update.callback_query.message.reply_text if from_callback else update.message.reply_text

    message = await format_stats_message(user.id)
    await reply_fn(message, parse_mode=ParseMode.MARKDOWN)
